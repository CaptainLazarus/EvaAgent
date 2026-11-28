"""Prevent missing measurements and failed attempts from becoming improvements."""
import unittest
from summarize import summarize_subject


def record(alarms, seconds, status='completed'):
    return {'status': status, 'alarms': alarms, 'wall_seconds': seconds,
            'diagnostics': [{'file':'a.c','line':1,'message':'warning'}] if status=='completed' else [],
            'assertions': {'unknown':0,'invalid':0}, 'preconditions': {'unknown':1,'invalid':0},
            'statements_reached':20 if status=='completed' else None,
            'statements_total':30 if status=='completed' else None,'peak_rss_kb':1000}


class SummaryTests(unittest.TestCase):
    def test_timeout_is_missing_and_escalation_retains_previous(self):
        good, failed = record(5, 2), record(None, 60, 'timeout')
        subject = {'subject':'fixture','llm':[], 'fixed':{
            'default':{'runs':[good]*3,'all_completed':True,'consistent':True,
                       'representative':good,'wall_seconds_median':2},
            'precision5':{'runs':[failed]*3,'all_completed':False,'consistent':False,'representative':None},
            'precision11':{'runs':[failed]*3,'all_completed':False,'consistent':False,'representative':None}}}
        rows = {r['policy']:r for r in summarize_subject(subject)}
        self.assertIsNone(rows['precision5']['alarms_median'])
        self.assertEqual(rows['precision5']['wall_seconds_median'],60)
        self.assertEqual(rows['escalation']['alarms_median'],5)
        self.assertEqual(rows['escalation']['wall_seconds_median'],62)
        self.assertEqual(rows['escalation']['failed_analyses'],1)


if __name__ == '__main__':
    unittest.main()
