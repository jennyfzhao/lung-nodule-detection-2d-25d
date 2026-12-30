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
