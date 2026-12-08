import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'scripts'))
import data_rules as D


def rules(r):
    return sorted({rule for rule, _ in D.problems(r)})


OK = {'id': 'x', 'hardware': 'Mac Studio M3 Ultra 512GB', 'hardware_family': 'Mac', 'concurrency': '单流',
      'en': {'concurrency': 'single stream'}, 'metric_en': 'decode 30', 'tags': []}


class Rules(unittest.TestCase):
    def test_clean_row(self):
        self.assertEqual(rules(OK), [])

    def test_english_has_cjk(self):
        self.assertEqual(rules({**OK, 'metric_en': 'decode 30，fast'}), ['english_has_cjk'])
        self.assertEqual(rules({**OK, 'en': {'concurrency': '单流'}}), ['english_has_cjk'])
        self.assertEqual(rules({**OK, 'metric_en': 'decode 𠮷'}), ['english_has_cjk'])
        self.assertEqual(rules({**OK, 'metric_en': 'decode ㇰ'}), ['english_has_cjk'])

    def test_chinese_has_kana(self):
        self.assertEqual(rules({**OK, 'metric': 'デコード 30'}), ['chinese_has_kana'])
        self.assertEqual(rules({**OK, 'metric': 'ﾃﾞｺｰﾄﾞ 30'}), ['chinese_has_kana'])
        self.assertEqual(rules({**OK, 'metric': '解码 30；原文: デコード'}), [])

    def test_concurrency(self):
        self.assertEqual(rules({**OK, 'concurrency': None}), ['concurrency_unset'])
        self.assertEqual(rules({**OK, 'concurrency': '  '}), ['concurrency_unset'])
        self.assertEqual(rules({**OK, 'concurrency': '未写'}), ['concurrency_not_stated_mismatch'])
        self.assertEqual(rules({**OK, 'concurrency': '未写', 'en': {'concurrency': 'Not stated'}}), [])
        self.assertEqual(rules({**OK, 'concurrency': '未写', 'en': {'concurrency': ' not stated '}}), [])

    def test_offload_and_mac_memory(self):
        pc = {**OK, 'hardware_family': 'NVIDIA 消费级', 'tags': ['offload']}
        self.assertEqual(rules({**pc, 'hardware': 'RTX 4090 + 系统内存'}), ['offload_without_ram_size'])
        self.assertEqual(rules({**pc, 'hardware': 'RTX 4090 + 192GB DDR5'}), [])
        self.assertEqual(rules({**pc, 'hardware': '3× RTX 3090 + EPYC 9124 + 128GB + 1 块 NVMe'}), [])
        self.assertEqual(rules({**pc, 'hardware': 'RTX 4090 24GB + 系统内存'}), ['offload_without_ram_size'])
        self.assertEqual(rules({**pc, 'hardware': 'RTX 4090 + 24GB (VRAM)'}), ['offload_without_ram_size'])
        self.assertEqual(rules({**pc, 'hardware': 'RTX 5090 32GB（约 250GB 卸载到系统内存）'}), ['offload_without_ram_size'])
        self.assertEqual(rules({**pc, 'hardware': '2× DGX Spark'}), [])
        self.assertEqual(rules({**pc, 'hardware': 'Intel Arc B390 64GB 统一内存'}), [])
        self.assertEqual(rules({**OK, 'tags': ['offload'], 'hardware': 'Mac Studio M3 Ultra 256GB'}), [])
        self.assertEqual(rules({**OK, 'hardware': 'Mac Studio M3 Ultra'}), ['mac_without_memory_size'])
        self.assertEqual(rules({**OK, 'hardware': 'Mac Studio M3 Ultra（1TB SSD）'}), ['mac_without_memory_size'])
        self.assertEqual(rules({**OK, 'hardware': 'Mac Studio M3 Ultra (1TB PCIe SSD)'}), ['mac_without_memory_size'])

    def test_omlx(self):
        url = 'https://omlx.ai/benchmarks/performance/kri0kz87'
        good = {**OK, 'source_url': url, 'metric': 'oMLX v0.8.3，解码 87', 'metric_en': 'oMLX v0.8.3, decode 87'}
        self.assertEqual(rules(good), [])
        self.assertEqual(rules({**good, 'source_url': 'https://omlx.ai/benchmarks'}), ['omlx_not_a_benchmark_page'])
        self.assertEqual(rules({**good, 'metric_en': 'decode 87'}), ['omlx_without_version'])
        self.assertEqual(rules({**good, 'metric_en': 'oMLX v0.8oops'}), ['omlx_without_version'])
        self.assertEqual(rules({**good, 'metric_en': 'oMLX v0.8.3-rcx'}), ['omlx_without_version'])
        self.assertEqual(rules({**good, 'metric_en': 'Ran oMLX v0.8.3.'}), [])
        self.assertEqual(rules({**good, 'metric': 'oMLX v0.8.5.dev1，解码 87'}), [])
        self.assertEqual(rules({**good, 'source_url': 'https://omlx.ai./benchmarks'}), ['omlx_not_a_benchmark_page'])
        self.assertEqual(rules({**OK, 'source_url': 'https://example.com/r?from=omlx.ai'}), [])

    def test_source_levels(self):
        self.assertEqual(rules({**OK, 'source_url': 'https://llm-speed.com/run/1', 'source_level': '实测'}), ['llm_speed_not_claimed'])
        self.assertEqual(rules({**OK, 'measured_by': 'llmspeed', 'source_level': '官方'}), ['llm_speed_not_claimed'])
        self.assertEqual(rules({**OK, 'source_url': 'https://llm-speed.com/run/1', 'source_level': '宣称'}), [])
        self.assertEqual(rules({**OK, 'source_level': '转述', 'date': '2026-10-24'}), ['relayed_after_original_source_rule'])
        self.assertEqual(rules({**OK, 'source_level': '转述', 'date': '2026-09-30'}), [])

    def test_known_list_cannot_grow(self):
        self.assertEqual(D.added({'mac_without_memory_size': ['a', 'b']}, {'mac_without_memory_size': ['a']}),
                         [('mac_without_memory_size', 'b')])
        self.assertEqual(D.added({'concurrency_unset': ['a']}, {'concurrency_unset': ['a', 'b']}), [])


class Dataset(unittest.TestCase):
    def test_no_new_violations_and_known_list_only_shrinks(self):
        new, fixed = D.new_and_fixed(*D.load())
        self.assertEqual(new, [], 'new rows break a data rule')
        self.assertEqual(fixed, [], 'these rows are fixed; remove them from data/known_violations.json')


if __name__ == '__main__':
    unittest.main()
