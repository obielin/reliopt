import csv
import io
import json

import pytest

from reliopt.compiler.pareto import Candidate
from reliopt.compiler.result import CompileResult
from reliopt.contracts.base import ContractResult
from reliopt.objectives.base import ObjectiveScore


@pytest.fixture
def result():
    def candidate(name, config, accuracy, cost, satisfied, observed):
        return Candidate(
            id=name,
            config=config,
            objective_scores=[
                ObjectiveScore("accuracy", accuracy, "maximise"),
                ObjectiveScore("cost", cost, "minimise"),
            ],
            contract_results=[ContractResult("valid", satisfied, observed)],
        )

    return CompileResult(
        [
            candidate(
                "best",
                {"model": 'fast, "quoted"', "options": {"steps": [1, 2]}},
                0.987654321,
                0.0,
                True,
                0.987654321,
            ),
            candidate("dominated", {"model": "slow"}, 0.25, 1.0, True, 0.0),
            candidate(
                "rejected", {"model": "other", "batch": 0}, 1.0, -1.0, False, None
            ),
        ]
    )


def test_compile_result_json_exports_all_candidates(result):
    data = json.loads(json.dumps(result.to_json()))
    assert data[0] == {
        "candidate_id": "best",
        "config": {"model": 'fast, "quoted"', "options": {"steps": [1, 2]}},
        "objectives": {"accuracy": 0.987654321, "cost": 0.0},
        "contracts": {"valid": {"satisfied": True, "observed_value": 0.987654321}},
        "pareto_optimal": True,
    }
    assert [row["pareto_optimal"] for row in data] == [True, False, False]
    assert data[1]["contracts"]["valid"]["observed_value"] == 0.0
    assert data[2]["contracts"]["valid"] == {"satisfied": False, "observed_value": None}


def test_compile_result_csv_preserves_values_and_missing_columns(result):
    reader = csv.DictReader(io.StringIO(result.to_csv()))
    rows = list(reader)
    assert reader.fieldnames[:2] == ["candidate_id", "pareto_optimal"]
    assert [row["candidate_id"] for row in rows] == ["best", "dominated", "rejected"]
    assert [row["pareto_optimal"] for row in rows] == ["True", "False", "False"]
    assert rows[0]["config.model"] == 'fast, "quoted"'
    assert json.loads(rows[0]["config.options"]) == {"steps": [1, 2]}
    assert float(rows[0]["objectives.accuracy"]) == 0.987654321
    assert float(rows[0]["objectives.cost"]) == 0.0
    assert rows[0]["contracts.valid.satisfied"] == "True"
    assert rows[1]["config.options"] == ""
    assert float(rows[1]["contracts.valid.observed_value"]) == 0.0
    assert rows[2]["contracts.valid.satisfied"] == "False"
    assert rows[2]["contracts.valid.observed_value"] == ""
    assert rows[2]["config.batch"] == "0"


def test_exported_config_is_independent_of_the_candidate(result):
    exported = result.to_json()
    exported[0]["config"]["options"]["steps"].append(3)
    assert result.candidates[0].config["options"]["steps"] == [1, 2]


def test_compile_result_empty_exports():
    result = CompileResult([])
    assert result.to_json() == []
    assert list(csv.reader(io.StringIO(result.to_csv()))) == [
        ["candidate_id", "pareto_optimal"]
    ]
