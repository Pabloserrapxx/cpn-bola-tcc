import unittest

from scripts.audit_performance_records import correlate


class MonitorCorrelationTests(unittest.TestCase):
    def test_gateway_error_has_no_cpn_decision_and_keeps_its_http_status(self):
        samples = [
            dict(measurement_id='measure-0', status=200, body_valid=True, error_type=None),
            dict(measurement_id='measure-1', status=502, body_valid=False, error_type=None),
        ]
        records = [dict(measurement_id='measure-0', status='fired'),
                   dict(measurement_id='', status='transport_error')]
        result = correlate(records, samples)
        self.assertEqual([], result['valid_without_fire'])
        self.assertEqual([dict(measurement_id='measure-1', http_status=502, error_type=None)],
                         result['without_decision'])
        self.assertEqual({'transport_error': 1}, result['unindexed_errors_including_setup'])

    def test_equal_counts_do_not_hide_swapped_identifiers(self):
        samples = [
            dict(measurement_id='measure-0', status=200, body_valid=True, error_type=None),
            dict(measurement_id='measure-1', status=429, body_valid=False, error_type=None),
        ]
        records = [dict(measurement_id='measure-1', status='fired')]
        result = correlate(records, samples)
        self.assertEqual(['measure-0'], result['valid_without_fire'])
        self.assertEqual(['measure-1'], result['fired_without_valid_response'])


if __name__ == '__main__':
    unittest.main()
