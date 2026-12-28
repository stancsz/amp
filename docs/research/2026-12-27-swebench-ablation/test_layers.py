import unittest
from layers import full_offload
from start_owned import ready


class LayerTests(unittest.TestCase):
    def test_exact_model_specific_offload(self):
        prefix = ("general.architecture str = dory2\ndory2.num_loops int = 4\n"
                  "n_ctx_seq = 16384\nn_seq_max = 1\nCUDA0 model loaded\n")
        for count, accepted in (("37/37", False), ("52/53", False), ("53/54", False),
                                ("53/53", True)):
            log = prefix + f"offloaded {count} layers to GPU"
            self.assertEqual(bool(ready(log)), accepted)
        self.assertFalse(full_offload("offloaded 37/37 layers to GPU\noffloaded 53/53 layers to GPU"))
        self.assertFalse(full_offload(""))
