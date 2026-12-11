"""Important integrity checks for the explicit fixed-data validation runner."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("core_runner",ROOT / "scripts/validation/run_core_validation.py")
runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)

class ValidationProvenanceTests(unittest.TestCase):
    def test_no_manifest_cannot_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            result=runner.validate_saved_case({"case_id":"test","language":"R","output":Path(tmp)})
            self.assertEqual(result["status"],"failed")

    def test_old_success_without_script_provenance_cannot_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            (path / "validation_manifest.json").write_text(json.dumps({"status":"passed","checks":{"completed":True}}),encoding="utf-8")
            script=path / "case.py";script.write_text("print('changed')",encoding="utf-8")
            result=runner.validate_saved_case({"case_id":"test","language":"Python","output":path,"script":script})
            self.assertEqual(result["status"],"failed")

    def test_six_case_ids_use_same_dataset_pair(self):
        cases=[case for dataset in runner.SCRIPTS for case in runner.commands(dataset,"python","Rscript")]
        self.assertEqual(len({x["case_id"] for x in cases}),6)
        for dataset in runner.SCRIPTS:
            pair=[x for x in cases if x["dataset"]==dataset]
            inputs=[x["command"][x["command"].index("--input")+1] for x in pair]
            self.assertEqual(inputs[0],inputs[1])

    def valid_fixture(self, path):
        output=path / "outputs/core_validation/pbmc_python";output.mkdir(parents=True)
        source=path / "outputs/core_validation/data/pbmc";source.mkdir(parents=True)
        script=path / "examples/core/pbmc3k.py";script.parent.mkdir(parents=True);script.write_text("# fixture",encoding="utf-8")
        helper=script.parent / "common.py";helper.write_text("# helper",encoding="utf-8")
        input_file=source / "counts.mtx";input_file.write_text("original input",encoding="utf-8")
        output_file=output / "result.csv";output_file.write_text("original output",encoding="utf-8")
        source_manifest=source / "source_manifest.json"
        source_manifest.write_text(json.dumps({"files":[{"path":str(input_file.relative_to(path)),"sha256":runner.sha256(input_file)}]}),encoding="utf-8")
        content={"case_id":"fixture","status":"passed","checks":{"completed":True},"script_sha256":runner.sha256(script),"helper_sha256":runner.sha256(helper),"source_manifest_sha256":runner.sha256(source_manifest),"artifacts":[{"path":str(output_file.relative_to(path)),"sha256":runner.sha256(output_file)}]}
        manifest=output / "validation_manifest.json";manifest.write_text(json.dumps(content),encoding="utf-8")
        return {"case_id":"fixture","language":"Python","dataset":"pbmc","script":script,"output":output},input_file,output_file,manifest

    def test_original_files_and_completed_checks_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp);case,_,_,_=self.valid_fixture(path)
            with patch.object(runner,"ROOT",path),patch.object(runner,"OUTPUT",path / "outputs/core_validation"):
                self.assertEqual(runner.validate_saved_case(case)["status"],"passed")

    def test_changed_source_is_rejected_even_if_source_manifest_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp);case,input_file,_,_=self.valid_fixture(path)
            input_file.write_text("modified input",encoding="utf-8")
            with patch.object(runner,"ROOT",path),patch.object(runner,"OUTPUT",path / "outputs/core_validation"):
                result=runner.validate_saved_case(case)
                self.assertEqual(result["status"],"failed");self.assertIn("Source input changed",result["failure"])

    def test_changed_artifact_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp);case,_,output_file,_=self.valid_fixture(path)
            output_file.write_text("modified output",encoding="utf-8")
            with patch.object(runner,"ROOT",path),patch.object(runner,"OUTPUT",path / "outputs/core_validation"):
                result=runner.validate_saved_case(case)
                self.assertEqual(result["status"],"failed");self.assertIn("Output artifact changed",result["failure"])

    def test_failed_check_overrides_success_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp);case,_,_,manifest=self.valid_fixture(path)
            content=json.loads(manifest.read_text());content["checks"]["completed"]=False;manifest.write_text(json.dumps(content))
            with patch.object(runner,"ROOT",path),patch.object(runner,"OUTPUT",path / "outputs/core_validation"):
                self.assertEqual(runner.validate_saved_case(case)["status"],"failed")

@unittest.skipUnless(importlib.util.find_spec("scipy"),"scipy required for matrix contract fixtures")
class CountContractTests(unittest.TestCase):
    def fixture(self,tmp, matrix, genes=("g1","g2"), cells=("c1","c2")):
        from scipy.io import mmwrite
        from scipy.sparse import csr_matrix
        tmp.mkdir()
        mmwrite(tmp / "input_counts.mtx",csr_matrix(matrix))
        (tmp / "input_genes.tsv").write_text("\n".join(genes)+"\n",encoding="utf-8")
        (tmp / "input_cells.tsv").write_text("\n".join(cells)+"\n",encoding="utf-8")

    def test_same_total_different_counts_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            left=Path(tmp)/"left";right=Path(tmp)/"right"
            self.fixture(left,[[1,2],[3,4]])
            self.fixture(right,[[2,1],[3,4]])
            with self.assertRaisesRegex(ValueError,"matrices differ"): runner.compare_count_contract(left,right)

    def test_equal_counts_different_id_order_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            left=Path(tmp)/"left";right=Path(tmp)/"right"
            self.fixture(left,[[1,2],[3,4]])
            self.fixture(right,[[1,2],[3,4]],genes=("g2","g1"))
            with self.assertRaisesRegex(ValueError,"IDs differ"): runner.compare_count_contract(left,right)

    def test_true_equality_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            left=Path(tmp)/"left";right=Path(tmp)/"right"
            for path in [left,right]: self.fixture(path,[[1,2],[3,4]])
            result=runner.compare_count_contract(left,right)
            self.assertTrue(result["all_entries_equal"])
            self.assertEqual(result["total_counts"],10)

if __name__=="__main__":unittest.main()
