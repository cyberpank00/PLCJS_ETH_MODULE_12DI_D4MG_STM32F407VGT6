"""Check the HW 2.0 board contract after CubeMX regeneration or a release build."""
import re
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# hw-12di-2.0, U3 pads 4,3,2,1,91,88,80,78,70,68,66,64 in DI0_MCU..DI11_MCU order.
INPUTS = "PE5 PE4 PE3 PE2 PB5 PD7 PC12 PC10 PA11 PA9 PC9 PC7".split()


class HardwareTest(unittest.TestCase):
    def test_pinout(self):
        ioc = next(ROOT.glob("*.ioc")).read_text(encoding="utf-8").splitlines()
        header = (ROOT / "Core/Inc/main.h").read_text(encoding="utf-8")
        defines = dict(re.findall(r"^#define\s+(\w+)\s+(\w+)$", header, re.M))
        pins = {f"DI{i}": pin for i, pin in enumerate(INPUTS)}
        pins.update(STAT_LED="PD13", FACT_RES="PD15", ETHRST="PD11", ETHINT="PB1")
        for label, pin in pins.items():
            with self.subTest(label=label):
                self.assertIn(f"{pin}.GPIO_Label={label}", ioc)
                self.assertEqual(defines[label + "_GPIO_Port"], "GPIO" + pin[1])
                self.assertEqual(defines[label + "_Pin"], "GPIO_PIN_" + pin[2:])
                if label.startswith("DI") or label == "FACT_RES":
                    self.assertIn(f"{pin}.Signal=GPIO_Input", ioc)
                    self.assertIn(f"{pin}.GPIO_PuPd=GPIO_PULLUP", ioc)

    def test_channel_order(self):
        driver = (ROOT / "Application/di/di_module.c").read_text(encoding="utf-8")
        pairs = re.findall(r"DI(\d+)_GPIO_Port,\s*DI(\d+)_Pin", driver)
        self.assertEqual(pairs, [(str(i), str(i)) for i in range(12)])
        for name in ("README.md", "README_EN.md"):
            doc = (ROOT / name).read_text(encoding="utf-8")
            for i, pin in enumerate(INPUTS):
                self.assertRegex(doc, rf"(?m)^\| DI{i+1} \| {i} \| .* \| {pin} \|$")

    def test_images(self):
        for config in ("Debug", "Release"):
            image = ROOT / "build" / config / (next(ROOT.glob("*.ioc")).stem + ".bin")
            with self.subTest(config=config):
                if not image.exists():
                    self.skipTest(f"Build {config} first")
                data = image.read_bytes()
                magic, product, hw, _, fw = struct.unpack_from("<IIHHI", data, 0x200)
                self.assertEqual((magic, product, hw), (0x504C434A, 0x504C1201, 0x0200))
                self.assertEqual(fw >> 8, hw >> 8)
                self.assertLessEqual(len(data), 256 * 1024)


if __name__ == "__main__":
    unittest.main()
