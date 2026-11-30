"""Stage4 adapter for the existing bounded temporal HTTP sequence.

Use --expected expected-standing.json and the standing-corpus local mock. The
inherited driver compares whole fields/history/feed/as_of/values and reconciles
external charges. This module has been syntax-checked only before a candidate.
"""
import argparse
from temporal_review import TemporalReview

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for argument in ('service','mock','expected','out','sha'):
        parser.add_argument('--'+argument,required=True)
    args=parser.parse_args()
    assert len(args.sha)==40 and all(c in '0123456789abcdef' for c in args.sha)
    review=TemporalReview(args)
    try:
        review.run()
    finally:
        review.save()
    assert all(row['ok'] for row in review.rows)
