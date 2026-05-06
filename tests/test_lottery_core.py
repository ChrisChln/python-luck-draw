import unittest

from src.lottery.core import LotteryError, LotteryPool, normalize_participants
from src.lottery.app import parse_draw_count


class NormalizeParticipantsTests(unittest.TestCase):
    def test_trims_names_and_removes_empty_lines(self) -> None:
        result = normalize_participants([" Alice ", "", "Bob", "   "])

        self.assertEqual(result, ["Alice", "Bob"])

    def test_rejects_duplicate_names_case_insensitively(self) -> None:
        with self.assertRaisesRegex(LotteryError, "Duplicate participant"):
            normalize_participants(["Alice", "alice"])


class LotteryPoolTests(unittest.TestCase):
    def test_draws_requested_number_without_repeating_winners(self) -> None:
        pool = LotteryPool(["A", "B", "C"], seed=7)

        first = pool.draw(2)
        second = pool.draw(1)

        self.assertEqual(len(first), 2)
        self.assertEqual(len(second), 1)
        self.assertEqual(len(set(first + second)), 3)
        self.assertEqual(pool.remaining_count, 0)

    def test_rejects_draw_count_larger_than_remaining_pool(self) -> None:
        pool = LotteryPool(["A", "B"])

        with self.assertRaisesRegex(LotteryError, "not enough participants"):
            pool.draw(3)

    def test_reset_restores_all_participants(self) -> None:
        pool = LotteryPool(["A", "B"], seed=1)
        pool.draw(1)

        pool.reset()

        self.assertEqual(pool.remaining_count, 2)
        self.assertEqual(pool.winners, [])


class DrawCountParsingTests(unittest.TestCase):
    def test_parses_positive_draw_count(self) -> None:
        self.assertEqual(parse_draw_count("3"), 3)

    def test_rejects_non_numeric_draw_count(self) -> None:
        with self.assertRaisesRegex(LotteryError, "请输入有效人数"):
            parse_draw_count("abc")

    def test_rejects_zero_draw_count(self) -> None:
        with self.assertRaisesRegex(LotteryError, "人数必须大于 0"):
            parse_draw_count("0")


if __name__ == "__main__":
    unittest.main()
