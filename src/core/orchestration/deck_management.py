import random
from src.core.rules.contracts import Card


class DeckManagement:
    SUITS = ["P", "C", "D", "T"]

    def build_and_shuffle(self) -> list[str]:
        cards = [Card(rank=r, suit=s).id for s in self.SUITS for r in range(1, 14)]
        random.shuffle(cards)
        return cards

    def deal_cards(
        self, player_ids: list[str], deck: list[str]
    ) -> tuple[dict[str, list[str]], list[str]]:
        hands: dict[str, list[str]] = {pid: [] for pid in player_ids}
        for idx, pid in enumerate(player_ids):
            count = 11 if idx == 0 else 10
            hands[pid] = [deck.pop() for _ in range(count)]
        return hands, deck
