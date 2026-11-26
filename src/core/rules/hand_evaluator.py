from itertools import combinations
from .contracts import Card


class HandEvaluator:
    @staticmethod
    def is_valid_set(cards: list[Card]) -> bool:
        if len(cards) not in (3, 4):
            return False
        ranks = [c.rank for c in cards]
        suits = [c.suit for c in cards]
        # Mismo número con palos distintos
        if len(set(ranks)) == 1 and len(set(suits)) == len(cards):
            return True
        # Escalera consecutiva ascendente del mismo palo
        if len(set(suits)) == 1:
            sorted_ranks = sorted(ranks)
            return all(
                sorted_ranks[i] + 1 == sorted_ranks[i + 1]
                for i in range(len(sorted_ranks) - 1)
            )
        return False

    def detect_sets(self, hand: list[Card]) -> list[list[Card]]:
        valid_groups: list[list[Card]] = []
        for size in (4, 3):
            for comb in combinations(hand, size):
                group = list(comb)
                if self.is_valid_set(group):
                    valid_groups.append(group)
        return valid_groups

    def calculate_leftover_points(self, hand: list[Card]) -> int:
        best_leftover = sum(c.points for c in hand)
        for group in self.detect_sets(hand):
            group_ids = {c.id for c in group}
            remaining = [c for c in hand if c.id not in group_ids]
            score = self.calculate_leftover_points(remaining)
            if score < best_leftover:
                best_leftover = score
        return best_leftover

    def find_exact_partition(
        self, hand: list[Card], required_sizes: list[int]
    ) -> tuple[list[list[Card]], list[Card]] | None:
        if not required_sizes:
            return [], hand
        target_size = required_sizes[0]
        for comb in combinations(hand, target_size):
            group = list(comb)
            if self.is_valid_set(group):
                used_ids = {c.id for c in group}
                rest = [c for c in hand if c.id not in used_ids]
                sub = self.find_exact_partition(rest, required_sizes[1:])
                if sub is not None:
                    return [group] + sub[0], sub[1]
        return None
