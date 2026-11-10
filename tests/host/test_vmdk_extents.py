"""Fix a: host/vmdk_extents.py lists the data files a VMDK descriptor names, or fails."""

import os
import subprocess
import sys
import tempfile
import unittest

HOST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "host")
SCRIPT = os.path.join(HOST_DIR, "vmdk_extents.py")
sys.path.insert(0, HOST_DIR)
import vmdk_extents  # noqa: E402

HEADER = ('# Disk DescriptorFile\nversion=1\nencoding="UTF-8"\nparentCID=ffffffff\n'
          'isNativeSnapshot="no"\ncreateType="monolithicFlat"\n\n# Extent description\n')


class Dir:
    def __init__(self):
        self._t = tempfile.TemporaryDirectory()
        self.path = self._t.name

    def file(self, name, data):
        p = os.path.join(self.path, name)
        with open(p, "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
        return p

    def close(self):
        self._t.cleanup()


class TestExtents(unittest.TestCase):
    def setUp(self):
        self.d = Dir()

    def tearDown(self):
        self.d.close()

    def check_fails(self, descriptor_text, needle):
        p = self.d.file("disk.vmdk", descriptor_text)
        with self.assertRaises(ValueError) as cm:
            vmdk_extents.extents(p)
        self.assertIn(needle, str(cm.exception))

    def test_real_shape_lists_the_data_file(self):
        self.d.file("disk-qemu", b"\0" * 8 * 512)
        p = self.d.file("disk-qemu.vmdk", HEADER + 'RW 8 FLAT "disk-qemu" 0\n')
        self.assertEqual(vmdk_extents.extents(p), [(os.path.join(self.d.path, "disk-qemu"), 8, 0)])

    def test_several_extents_and_offset(self):
        self.d.file("a", b"\0" * 4 * 512)
        self.d.file("b", b"\0" * 6 * 512)
        p = self.d.file("disk.vmdk", HEADER + 'RW 4 FLAT "a" 0\nRDONLY 4 FLAT "b" 2\n')
        self.assertEqual([os.path.basename(x[0]) for x in vmdk_extents.extents(p)], ["a", "b"])

    def test_missing_data_file(self):
        self.check_fails(HEADER + 'RW 8 FLAT "nothere" 0\n', "is missing")

    def test_data_file_too_short(self):
        self.d.file("short", b"\0" * 7 * 512)
        self.check_fails(HEADER + 'RW 8 FLAT "short" 0\n', "descriptor needs 4096")

    def test_offset_counts_toward_size(self):
        self.d.file("f", b"\0" * 8 * 512)
        self.check_fails(HEADER + 'RW 8 FLAT "f" 1\n', "descriptor needs 4608")

    def test_zero_sectors(self):
        self.d.file("f", b"\0" * 512)
        self.check_fails(HEADER + 'RW 0 FLAT "f" 0\n', "descriptor needs 0")

    def test_path_outside_folder_is_refused(self):
        self.check_fails(HEADER + 'RW 8 FLAT "../escape" 0\n', "plain name")
        self.check_fails(HEADER + 'RW 8 FLAT "/abs/file" 0\n', "plain name")
        self.check_fails(HEADER + 'RW 8 FLAT ".." 0\n', "plain name")

    def test_non_flat_type_is_refused(self):
        self.d.file("s", b"\0" * 8 * 512)
        self.check_fails(HEADER + 'RW 8 SPARSE "s"\n', "only FLAT")

    def test_no_extents(self):
        self.check_fails(HEADER, "no extent lines")

    def test_no_header(self):
        self.check_fails('RW 8 FLAT "x" 0\n', "no '# Disk DescriptorFile' header")

    def test_unrecognised_line(self):
        self.check_fails(HEADER + "garbage line here\n", "unrecognised line")

    def test_binary_file(self):
        self.check_fails(bytes(range(256)) * 4, "not a UTF-8 text descriptor")

    def test_empty_file(self):
        self.check_fails(b"", "is not a VMDK text descriptor")


class TestCli(unittest.TestCase):
    def test_prints_path_relative_to_given_descriptor_path(self):
        d = Dir()
        try:
            os.makedirs(os.path.join(d.path, "output"))
            with open(os.path.join(d.path, "output", "disk-qemu"), "wb") as f:
                f.write(b"\0" * 1024)
            with open(os.path.join(d.path, "output", "disk-qemu.vmdk"), "w") as f:
                f.write(HEADER + 'RW 2 FLAT "disk-qemu" 0\n')
            p = subprocess.run([sys.executable, "-I", SCRIPT, "output/disk-qemu.vmdk"], cwd=d.path,
                               capture_output=True, text=True, timeout=30)
            self.assertEqual((p.returncode, p.stdout), (0, "output/disk-qemu\n"), p.stderr)
            os.remove(os.path.join(d.path, "output", "disk-qemu"))
            p = subprocess.run([sys.executable, "-I", SCRIPT, "output/disk-qemu.vmdk"], cwd=d.path,
                               capture_output=True, text=True, timeout=30)
            self.assertEqual(p.returncode, 1)
            self.assertIn("is missing", p.stderr)
        finally:
            d.close()


if __name__ == "__main__":
    unittest.main()
