import csv
from collections import Counter
from pathlib import Path
import pytest
from archive_run import archive, sanitize_config
from build_manifest import build_rows
from select_cohort import sample_records

def test_selection_excludes_existing_and_ambiguous():
    rows = [dict(PatientID=p, SeriesInstanceUID=u) for p,u in [('old','a'),('new','b'),('ambiguous','c'),('ambiguous','d')]]
    chosen, total = sample_records(rows, Counter(dict(a=1,b=1,c=1,d=1)), {'old'}, 1, 42)
    assert chosen == [rows[1]] and total == 1
    with pytest.raises(ValueError):
        sample_records(rows, Counter(), set(), 1, 42)

def test_build_rows_frozen_partition():
    rows=[dict(PatientID='p1',SeriesInstanceUID='a'), dict(PatientID='p2',SeriesInstanceUID='b')]
    dicom={('p1','a'):{Path('ct1')},('p2','b'):{Path('ct2')}}
    xml={'a':[Path('a.xml')],'b':[Path('b.xml')]}
    selected=build_rows(rows, dicom, xml, {'p1':'train','p2':'test'}, ['test'])
    assert selected[0]['patient_id']=='p2' and len(selected)==1
    with pytest.raises(ValueError):
        build_rows(rows, dicom, {'a':[Path('a.xml')],'b':[]})

def test_archive_allowlist(tmp_path):
    src=tmp_path/'original'; src.mkdir()
    for name in ['results.csv','confusion_matrix.svg','val_batch0_pred.jpg','secret.txt']:
        (src/name).write_text('test')
    (src/'args.yaml').write_text('save_dir: /Users/example/private\nepochs: 20\n')
    (src/'weights').mkdir();(src/'weights/best.pt').write_bytes(b'checkpoint')
    dst=tmp_path/'archive'
    archive(src,dst)
    assert set(p.name for p in dst.iterdir())=={'results.csv','confusion_matrix.svg','args.yaml','provenance.json'}
    assert '/Users/' not in (dst/'args.yaml').read_text()
    with pytest.raises(FileExistsError):
        archive(src,dst)

def test_expanded_frozen_split():
    from freeze_expansion import freeze
    pilot=[dict(patient_id="old",series_uid="old-series")]
    expanded=[dict(patient_id=f"new{i}",series_uid=str(i)) for i in range(11)]
    qc={r["patient_id"]:dict(series_uid=r["series_uid"],status="pass") for r in expanded}
    qc["new10"]["status"]="review"
    rows, split=freeze(pilot,expanded,qc,seed=42)
    assert len(rows)==11 and split["old"]=="train" and "new10" not in split
    assert list(split.values()).count("test")==2 and list(split.values()).count("val")==2
    assert freeze(pilot,expanded,qc,seed=42)==(rows,split)

def test_fixed_budget_sampling():
    from balance_dataset import sample_training
    pos=["p1","p2"]
    neg=[f"n{i}" for i in range(8)]
    a=sample_training(pos,neg,.4,42)
    assert len(a)==10 and sum(x in pos for x in a)==4
    assert set(pos).issubset(a) and len({x for x in a if x in neg})==6
    assert a==sample_training(pos,neg,.4,42)
    with pytest.raises(ValueError):
        sample_training(pos,neg,.1,42)

def test_balanced_dataset_preserves_holdouts(tmp_path):
    from balance_dataset import build
    import json
    src=tmp_path/"src";dst=tmp_path/"balanced"
    for part,n in [("train",8),("val",2),("test",2)]:
        for sub in ["images","labels"]:
            (src/sub/part).mkdir(parents=True)
        for i in range(n):
            (src/"images"/part/f"{i}.png").write_bytes(f"image {part} {i}".encode())
            (src/"labels"/part/f"{i}.txt").write_text("0 .5 .5 .3 .3" if i==0 else "")
    (src/"split.json").write_text(json.dumps({"a":"train","b":"val","c":"test"}))
    summary=build(src,dst,.25,42)
    assert summary["sampled_train_images"]==8 and summary["sampled_positive"]==2
    for part in ["val","test"]:
        for sub in ["images","labels"]:
            assert {p.name:p.read_bytes() for p in (src/sub/part).iterdir()}=={p.name:p.read_bytes() for p in (dst/sub/part).iterdir()}
    assert (src/"split.json").read_bytes()==(dst/"split.json").read_bytes()

def test_verify_context_dataset(tmp_path):
    from verify_context import verify
    from nodules.core import slice_rgb
    from PIL import Image
    import numpy as np
    import json
    source,context=tmp_path/"source",tmp_path/"context"
    volume=np.array([np.full((3,4),v) for v in (-1000,-300,400)])
    for root,mode in [(source,"2d"),(context,"2.5d")]:
        root.mkdir()
        (root/"split.json").write_text(json.dumps({"a":"train","b":"val","c":"test"}))
        for part in ("train","val","test"):
            for sub in ("images","labels"):
                (root/sub/part).mkdir(parents=True)
            for i in range(3):
                name=f"study00000_{i:04d}"
                Image.fromarray(slice_rgb(volume,i,mode)).save(root/"images"/part/(name+".png"))
                (root/"labels"/part/(name+".txt")).write_text("0 .5 .5 .2 .2" if i==1 else "")
    assert verify(source,context)=={"train":3,"val":3,"test":3}
    Image.fromarray(slice_rgb(volume,1,"2d")).save(context/"images"/"val"/"study00000_0001.png")
    with pytest.raises(ValueError,match="context channel mismatch"):
        verify(source,context)
