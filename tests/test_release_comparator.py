"""Tests for final release's explicit diagnostic-warning policy."""
import json
from pathlib import Path

import pandas as pd
import pytest

from public_run import _compare_csv_numeric


def compare(tmp_path, filename, reference, reproduced):
    a = tmp_path / filename
    b = tmp_path / 'reproduced.csv'
    pd.DataFrame(reference).to_csv(a, index=False)
    pd.DataFrame(reproduced).to_csv(b, index=False)
    return _compare_csv_numeric(a, b)


def test_wilcoxon_not_exempt(tmp_path):
    a = {'name':['Delta_5'], 'wilcoxon_p':[.001], 'rank_biserial_r':[.7]}
    b = {**a, 'wilcoxon_p':[.99]}
    assert compare(tmp_path, 'FAIR_contrasts.csv', a, b)[0] not in ('byte','numeric_tol','PASS_WITH_DIAGNOSTIC_WARNING')


def test_p_threshold_crossing_not_hidden_by_tolerance(tmp_path):
    a={'wilcoxon_p':[.0499999]}; b={'wilcoxon_p':[.0500001]}
    assert compare(tmp_path, 'FAIR_contrasts.csv', a,b)[0] == 'p_threshold_mismatch'


def test_rank_warning_is_explicit(tmp_path):
    a={'name':['Delta_5'],'delta_obs':[.002], 'rank_biserial_r':[.5], 'wilcoxon_p':[.03]}
    b={**a,'rank_biserial_r':[.7]}
    status, delta, detail=compare(tmp_path,'FAIR_contrasts.csv',a,b)
    assert status=='PASS_WITH_DIAGNOSTIC_WARNING'
    assert delta==pytest.approx(.2)
    assert json.loads(detail)[0]['n_different']==1
    assert json.loads(detail)[0]['column']=='rank_biserial_r'
    assert compare(tmp_path,'other.csv',a,b)[0]=='numeric_drift'


def test_jaccard_warning_and_consistency(tmp_path):
    a={'worst10_T1_count':[20], 'worst10_T2_count':[20], 'intersection':[18], 'union':[22], 'jaccard':[18/22]}
    b={**a,'intersection':[20],'union':[20],'jaccard':[1.]}
    v,d,detail=compare(tmp_path,'FAIR_worst10_jaccard_v10_2.csv',a,b)
    assert v=='PASS_WITH_DIAGNOSTIC_WARNING'
    assert {x['column'] for x in json.loads(detail)}=={'intersection','union','jaccard'}
    assert compare(tmp_path,'FAIR_worst10_jaccard_v10_2.csv',a,{**a,'jaccard':[0.]})[0]=='invalid_diagnostic'


def test_primary_difference_cannot_be_hidden_by_warning(tmp_path):
    a={'delta_obs':[.002], 'rank_biserial_r':[.5]}; b={'delta_obs':[.01], 'rank_biserial_r':[.7]}
    assert compare(tmp_path,'FAIR_contrasts.csv',a,b)[0]=='numeric_drift'


@pytest.mark.parametrize('a,b,expected',[(float('nan'),0.,'nan_mask'),(float('inf'),-float('inf'),'inf_sign_mismatch'),(1.,2.,'numeric_drift')])
def test_missing_and_infinite_values(tmp_path,a,b,expected):
    assert compare(tmp_path,'table.csv',{'value':[a]},{'value':[b]})[0]==expected
