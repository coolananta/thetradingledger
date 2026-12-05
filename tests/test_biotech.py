import unittest
from engine.biotech import trial_record, fda_records, date_value, normalized, collect
from unittest.mock import patch

class BiotechTests(unittest.TestCase):
    def test_exact_match(self):
        study={"protocolSection":{"identificationModule":{"nctId":"NCT12345678","briefTitle":"Study"},"sponsorCollaboratorsModule":{"leadSponsor":{"name":"Daré Bioscience, Inc."}},"statusModule":{"primaryCompletionDateStruct":{"date":"2027-04","type":"ESTIMATED"}}}}
        row=trial_record(study,"Dare Bioscience Inc")
        self.assertEqual(row["primary_type"],"ESTIMATED")
        self.assertEqual(row["primary_date"],"2027-04")
        self.assertIsNone(trial_record(study,"Other Bioscience Inc"))
    def test_fda_only_approved(self):
        r={"sponsor_name":"ACME, INC.","application_number":"NDA123456","submissions":[{"submission_status":"AP","submission_status_date":"20250311","submission_type":"SUPPL"},{"submission_status":"TA","submission_status_date":"20250201"},{"submission_status":"AP","submission_status_date":"20250231"}]}
        self.assertEqual(len(fda_records(r,"Acme Inc")),1)
        self.assertEqual(fda_records(r,"Other"),[])
    def test_dates(self):
        self.assertEqual(date_value("2026-02-30"),"")
        self.assertEqual(date_value("2026-02"),"2026-02")
        self.assertEqual(date_value("2026"),"2026")
    @patch("engine.biotech.fetch")
    def test_empty(self,fetch):
        fetch.side_effect=[{"studies":[]},{"results":[],"meta":{"results":{"total":0}}}]
        self.assertEqual(collect("Acme"),{"trials":[],"actions":[]})
    @patch("engine.biotech.fetch")
    def test_error_propagates(self,fetch):
        fetch.side_effect=RuntimeError("network")
        with self.assertRaises(RuntimeError):
            collect("Acme")

    @patch("engine.biotech.fetch")
    def test_verified_application(self,fetch):
        fetch.side_effect=[{"studies":[]},{"results":[],"meta":{"results":{"total":0}}},
            {"results":[{"application_number":"BLA123456","sponsor_name":"Child LLC","submissions":[{"submission_status":"AP","submission_status_date":"20250401"}]}]}]
        rows=collect("Parent Inc",[{"application":"BLA123456","sponsor":"Child LLC","relationship_source":"https://fda.gov/source"}])["actions"]
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["relationship_source"],"https://fda.gov/source")
