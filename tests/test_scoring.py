from __future__ import annotations

import unittest

from us_crowding_radar.models import NormalizedEquityData
from us_crowding_radar.scoring import score_equity


class ScoringTests(unittest.TestCase):
    def test_extreme_short_crowding_is_explainable(self) -> None:
        data = NormalizedEquityData(
            symbol="TEST",
            label="Test",
            price=10,
            short_percent=35,
            days_to_cover=12,
            borrow_fee=75,
            ftd_notional=50_000_000,
            dark_pool_notional=100_000_000,
            dark_pool_bid_pct=60,
            dark_pool_mid_pct=25,
            dark_pool_ask_pct=15,
            max_pain=15,
            put_call_ratio=2.5,
            reddit_mentions=300,
            reddit_change_pct=180,
        )
        result = score_equity(data)
        self.assertGreaterEqual(result.crowding_score or 0, 80)
        self.assertEqual(result.level, "极端")
        self.assertEqual(result.direction, "空头拥挤")
        self.assertEqual(result.coverage, 100)
        self.assertEqual(len(result.metrics), 6)
        self.assertTrue(any("借券" in signal for signal in result.signals))
        borrow = next(metric for metric in result.metrics if metric.key == "borrow")
        self.assertEqual(borrow.label, "做空持仓成本")
        self.assertIn("IB 年化参考借券费率", borrow.note)

    def test_low_coverage_is_not_presented_as_confident(self) -> None:
        data = NormalizedEquityData(
            symbol="TEST",
            label="Test",
            short_percent=30,
        )
        result = score_equity(data)
        self.assertEqual(result.level, "数据不足")
        self.assertEqual(result.coverage, 25)
        self.assertTrue(any("覆盖率" in risk for risk in result.risks))

    def test_bullish_options_and_social_can_mark_long_crowding(self) -> None:
        data = NormalizedEquityData(
            symbol="TEST",
            label="Test",
            price=100,
            short_percent=2,
            borrow_fee=1,
            dark_pool_bid_pct=15,
            dark_pool_mid_pct=25,
            dark_pool_ask_pct=60,
            max_pain=80,
            put_call_ratio=0.35,
            reddit_mentions=500,
            reddit_change_pct=250,
        )
        result = score_equity(data)
        self.assertEqual(result.direction, "多头拥挤")

    def test_social_decline_does_not_add_score_or_direction(self) -> None:
        data = NormalizedEquityData(
            symbol="TEST",
            label="Test",
            short_percent=5,
            borrow_fee=2,
            put_call_ratio=1,
            reddit_mentions=14,
            reddit_change_pct=-91.6,
        )
        result = score_equity(data)
        social = next(metric for metric in result.metrics if metric.key == "social")
        self.assertIsNone(social.score)
        self.assertEqual(social.direction, "neutral")
        self.assertIn("热度回落", social.note)

    def test_incomplete_core_data_is_pending_verification(self) -> None:
        data = NormalizedEquityData(
            symbol="TEST",
            label="Test",
            price=100,
            dark_pool_bid_pct=10,
            dark_pool_ask_pct=50,
            put_call_ratio=0.4,
            reddit_mentions=100,
            reddit_change_pct=100,
        )
        result = score_equity(data)
        self.assertGreaterEqual(result.coverage, 50)
        self.assertEqual(result.level, "待验证")
        self.assertEqual(result.confidence, "待验证")
        self.assertFalse(result.alert_eligible)

    def test_contract_failure_cannot_contribute_core_score(self) -> None:
        data = NormalizedEquityData(
            symbol="TEST",
            label="Test",
            price=100,
            short_percent=10,
            max_pain=150,
            dark_pool_bid_pct=20,
            dark_pool_ask_pct=50,
            reddit_mentions=100,
            reddit_change_pct=100,
            errors=[
                "options: response contract mismatch; required field was not normalized"
            ],
        )
        result = score_equity(data)
        options = next(metric for metric in result.metrics if metric.key == "options")
        self.assertIsNone(options.score)
        self.assertEqual(result.core_metrics_valid, 1)
        self.assertEqual(result.level, "待验证")

    def test_ftd_is_context_only_until_normalized(self) -> None:
        base = NormalizedEquityData(
            symbol="TEST",
            label="Test",
            short_percent=10,
            borrow_fee=5,
            put_call_ratio=1.2,
            dark_pool_bid_pct=30,
            dark_pool_ask_pct=40,
        )
        with_ftd = NormalizedEquityData(
            **{**base.__dict__, "ftd_notional": 500_000_000}
        )
        first = score_equity(base)
        second = score_equity(with_ftd)
        self.assertEqual(first.crowding_score, second.crowding_score)
        ftd = next(metric for metric in second.metrics if metric.key == "ftd")
        self.assertIsNone(ftd.score)
        self.assertIn("暂不计入评分", ftd.note)

    def test_score_stays_in_range(self) -> None:
        data = NormalizedEquityData(
            symbol="TEST",
            label="Test",
            short_percent=999,
            borrow_fee=999,
            ftd_notional=1e15,
            reddit_mentions=1e9,
        )
        result = score_equity(data)
        self.assertLessEqual(result.crowding_score or 0, 100)

    def test_low_score_uses_balanced_direction(self) -> None:
        data = NormalizedEquityData(
            symbol="TEST",
            label="Test",
            short_percent=3,
            borrow_fee=1.2,
            ftd_notional=120_000,
            dark_pool_bid_pct=34,
            dark_pool_mid_pct=33,
            dark_pool_ask_pct=33,
            put_call_ratio=1.05,
            reddit_mentions=3,
        )
        result = score_equity(data)
        self.assertEqual(result.level, "正常")
        self.assertEqual(result.direction, "结构平衡")


if __name__ == "__main__":
    unittest.main()
