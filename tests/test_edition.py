"""The source receipt has to match all three calculators, including offline builds."""
import gzip
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from edition import validate_edition
from refresh import read_table
from source import reference_period


class EditionChecks(unittest.TestCase):
    def setUp(self):
        files = ROOT / 'web/data'
        self.status = json.loads((files / 'status.json').read_text())
        self.history = json.loads((files / 'dollars.json').read_text())
        self.data = json.loads(gzip.decompress((files / 'edition.json.gz').read_bytes()))

    def validate(self):
        validate_edition(self.data, self.history, self.status)

    def test_november_2026_geography_check(self):
        self.validate()
        for place, prior, current in [('Canada', 165.4, 169.3), ('British Columbia', 159.5, 162.4),
                                      ('Nova Scotia', 169.1, 177.0)]:
            self.assertEqual(self.data['series'][place]['2025-11'][-1], prior)
            self.assertEqual(self.data['series'][place]['2026-11'][-1], current)

    def test_older_data_than_zip_metadata(self):
        self.status['source_periods']['18100004'] = '2099-12'
        with self.assertRaisesRegex(ValueError, 'metadata'):
            self.validate()

    def test_wrong_basket_year(self):
        self.data['weights']['Nova Scotia']['year'] = '2001'
        with self.assertRaisesRegex(ValueError, 'weight coverage'):
            self.validate()

    def test_historical_amount_and_basket_disagree(self):
        self.history['latest_month']['Canada']['index'] += 1
        with self.assertRaisesRegex(ValueError, 'disagrees'):
            self.validate()

    def test_middle_month_gap(self):
        self.data['rent']['v41692860'].pop('2017-02')
        with self.assertRaisesRegex(ValueError, 'Gap in rental'):
            self.validate()

    def test_missing_one_category_in_earlier_region(self):
        self.data['series']['Alberta']['2003-04'][1] = None
        with self.assertRaisesRegex(ValueError, 'Gap in spending'):
            self.validate()

    def test_wrong_csv_width(self):
        with patch('refresh.rows', return_value=iter([['GEO', 'REF_DATE'], ['Halifax']])):
            with self.assertRaisesRegex(ValueError, 'width'):
                list(read_table('18100004', {}))

    def test_mismatched_metadata_rejected(self):
        from io import BytesIO
        from zipfile import ZipFile
        with ZipFile(BytesIO(), 'w') as archive:
            archive.writestr('18100004_MetaData.csv',
                             'Product Id,Frequency,End Reference Period\n18100007,Monthly,2026-11-01\n')
            with self.assertRaisesRegex(ValueError, 'metadata'):
                reference_period(archive, '18100004')
