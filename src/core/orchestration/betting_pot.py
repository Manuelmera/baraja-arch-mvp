class BettingPot:
    def calculate_pot(self, bet_per_player: float, player_count: int) -> float:
        return round(bet_per_player * player_count, 2)

    def award_pot(self, pot: float, winner_id: str) -> dict[str, float | str]:
        return {"winner_id": winner_id, "amount_awarded": pot}
