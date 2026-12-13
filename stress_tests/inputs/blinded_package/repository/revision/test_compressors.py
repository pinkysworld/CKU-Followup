"""Prevent mislabeled compressor substitution and ratio clipping."""
import sys,unittest,gzip
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cku_sim.metrics.compressibility import compressibility_index

class CompressorContract(unittest.TestCase):
    def test_tiny_input_retains_header_overhead(self):
        raw=b'x'
        value=compressibility_index(raw,'gzip')
        self.assertEqual(value,len(gzip.compress(raw,compresslevel=9,mtime=0)))
        self.assertGreater(value,1)

    def test_zstd_never_silently_substitutes_gzip(self):
        with patch.dict(sys.modules,{'zstandard':None}):
            with self.assertRaisesRegex(ImportError,'cannot be substituted'):
                compressibility_index(b'content','zstd')

if __name__=='__main__':unittest.main()
