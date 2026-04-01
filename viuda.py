from __future__ import annotations  # safe forward refs on Python 3.8–3.10
from typing import Optional
import random
from collections import Counter
import time
import itertools

class Player:
    def __init__(self, name: str, *, game = None) -> None:
        self.name = name
        self.lives: int = 3
        self.hand: list[str] = []
        self.game: Optional[Game] | None = game 
        
    def add_card(self, card:str) -> None:
        self.hand.append(card)
        
    def remove_card(self, card:str) -> None:
        self.hand.remove(card)
    
    def change_hand(self) -> None:
        
        old_hand = self.hand[:]
        self.hand = self.game.table_cards[:]
        self.game.table_cards = old_hand
        
        if not self.game.table_visible:
                self.game.table_visible = True
                print("\n👁️ The table is now visible to all players!")
                              
    def clear_cards(self) -> None:
        self.hand = []
        
    def play(self,action: str, *, player_card: Optional[str] = None, table_card: Optional[str] = None) -> None:
        
        if not self.game:
            print(f"{self.name} is not in a game.")
            return

        if action == 'change_card':
            if player_card and table_card:
                if player_card in self.hand and table_card in self.game.table_cards:
                    self.remove_card(player_card)
                    self.add_card(table_card)

                    self.game.table_cards.remove(table_card)
                    self.game.table_cards.append(player_card)

                    print(f"{self.name} swapped {player_card} with {table_card} from the table.")
                else:
                    print(f"Invalid swap. Make sure {player_card} is in hand and {table_card} is on table.")
            else:
                print("You must specify both player_card and table_card to change a card.")
        
        elif action == 'change_hand':
            self.change_hand()
            print(f"{self.name} swaps their entire hand with the table.")
            
        elif action == 'pass':
            print(f"{self.name} passes their turn.")

        elif action == 'tap':
            print(f"{self.name} tapped! The final round begins.")
            self.game.last_lap = True

        else:
            print(f"Unknown action: {action}")
            
        

class Game:
    def __init__(self) -> None:
        self.players = []
        self.active_players: list[Player] = []
        self.round: int = 0
        self.wildcard_rank: Optional[str] = None
        self.last_lap : bool =  False
        self.turns_left : int = 0
        self.table_cards : list[str] = []
        self.deck = self.generate_deck()
        self.table_visible: bool = False
        
        random.seed(time.time_ns())
    
    def new_game(self, players: list[Player]) -> None:
        
        self.players = players
        self.active_players: list[Player] = players[:]
        random.shuffle(self.active_players)
        
        for player in self.players:
            player.game = self
                
    def generate_deck(self) -> list[str]:
        suits = ["S", "H", "D", "C"]
        ranks = ["A"] + [str(n) for n in range(2, 11)] + ["J", "Q", "K"]
        
        deck = [f"{rank}_{suit}" for suit in suits for rank in ranks]
        return deck
    
    def shuffle(self):
        random.shuffle(self.deck)
        
    def deal(self):
        
        card_pool = self.deck[:5 * (len(self.active_players) + 1)]

        while card_pool:
            for player in self.active_players:
                if not card_pool:
                    break
                card = card_pool.pop(0)
                player.add_card(card)

            if card_pool:
                card = card_pool.pop(0)
                self.table_cards.append(card)
                
    def evaluate_hand(self, player: Player, wildcard_rank: str | None = None) -> tuple[int, list[int]]:
        """
        Return (rank, sorted_values) for the player's poker hand.
        rank = 1–10 according to poker rules.
        sorted_values = descending list of card values for tie-breaking.
        Supports rank-based wildcards (e.g., all '2's are wild).
        """

        rank_values = {
            '2': 2, '3': 3, '4': 4, '5': 5, '6': 6,
            '7': 7, '8': 8, '9': 9, '10': 10,
            'J': 11, 'Q': 12, 'K': 13, 'A': 14
        }

        hand = player.hand
        if len(hand) < 5:
            return (0, [])

        ranks, suits = [], []
        wild_count = 0

        for card in hand:
            rank, suit = card.split("_")
            if rank == wildcard_rank:
                wild_count += 1
            else:
                ranks.append(rank)
                suits.append(suit)

        values = sorted([rank_values[r] for r in ranks])
        unique_suits = set(suits)

        # Helper: evaluate a fixed hand (no wilds)
        def rank_hand(values: list[int], suits: list[str]) -> tuple[int, list[int]]:
            is_flush = len(set(suits)) == 1 if suits else False
            is_straight = (max(values) - min(values) == 4) and len(set(values)) == 5
            is_royal = set(values) == {10, 11, 12, 13, 14}

            rank_counts = Counter(values)
            sorted_by_strength = sorted(rank_counts.items(), key=lambda x: (x[1], x[0]), reverse=True)
            sorted_values = [val for val, count in sorted_by_strength for _ in range(count)]

            if is_straight and is_flush and is_royal:
                rank = 10  # Royal Flush
            elif is_straight and is_flush:
                rank = 9   # Straight Flush
            elif 4 in rank_counts.values():
                rank = 8   # Four of a Kind
            elif sorted(rank_counts.values()) == [2, 3]:
                rank = 7   # Full House
            elif is_flush:
                rank = 6   # Flush
            elif is_straight:
                rank = 5   # Straight
            elif 3 in rank_counts.values():
                rank = 4   # Three of a Kind
            elif list(rank_counts.values()).count(2) == 2:
                rank = 3   # Two Pair
            elif 2 in rank_counts.values():
                rank = 2   # One Pair
            else:
                rank = 1   # High Card

            return (rank, sorted(sorted_values, reverse=True))

        # No wildcards? Just evaluate normally
        if wild_count == 0 or wildcard_rank is None:
            return rank_hand(values, suits)

        # --- Wildcard expansion ---
        all_values = list(rank_values.values())
        best_rank = (0, [])

        # Try all combinations for wildcards to find the best hand
        for combo in itertools.combinations_with_replacement(all_values, wild_count):
            test_values = values + list(combo)
            test_values.sort(reverse=True)

            # Handle possible flushes — wildcards can take any suit
            if len(unique_suits) == 1:
                test_suits = suits + [next(iter(unique_suits))] * wild_count
            else:
                test_suits = suits + [list(unique_suits)[0] if unique_suits else "S"] * wild_count

            rank_tuple = rank_hand(test_values, test_suits)
            
            if rank_tuple > best_rank:
                best_rank = rank_tuple

        return best_rank
             
    def determine_loser(self) -> Player:
        """
        Determine which player has the weakest poker hand.
        Returns the Player instance who lost the round.
        """
        results = []

        for player in self.active_players:
                
            rank, values = self.evaluate_hand(player, self.wildcard_rank)
            results.append((rank, values, player))

        # Sort players: lowest rank first, then lowest card values
        results.sort(key=lambda x: (x[0], x[1]))  # ascending = weakest first

        loser = results[0][2]  # player with weakest hand

        return loser
                
    def play_turn(self, player: Player) -> None:
        
        print(f"\n=== {player.name}'s turn ===")

        # Show current state
        print(f"Your cards: {', '.join(player.hand)}")
        
        if self.table_visible:
            print(f"Table cards: {', '.join(self.table_cards)}")
        else:
            masked = ["#_#" for _ in self.table_cards]
            print(f"Table cards: {', '.join(masked)}")

        # Repeat until a valid action is taken
        while True:
            print("\nActions:")
            print("1. change_card – Swap one of your cards with one from the table")
            print("2. change_hand – Swap your entire hand with the table")
            print("3. pass – Skip your turn")
            print("4. tap – End normal play; start final lap")

            action = input("\nChoose an action (1, 2, 3 or 4): ").strip()

            # ✅ Validate action input
            if action not in ["1", "2", "3", "4"]:
                print("❌ Invalid choice. Please enter 1, 2, 3 or 4.")
                continue  # start over

            # === Option 1: change_card ===
            if action == "1":
                if not hasattr(self, "table_visible") or not self.table_visible:
                    print("❌ You cannot swap only 1 cards right now — the table cards are not visible.")
                    continue  # skip to next action or prompt
                
                # Ask until valid card from hand is chosen
                while True:
                    player_card = input(f"Select a card from your hand {player.hand}: ").strip()
                    if player_card not in player.hand:
                        print("❌ Invalid card. Please choose one from your hand.")
                    else:
                        break

                # Ask until valid card from table is chosen
                while True:
                    table_card = input(f"Select a card from the table {self.table_cards}: ").strip()
                    if table_card not in self.table_cards:
                        print("❌ Invalid card. Please choose one from the table.")
                    else:
                        break

                # Perform the swap
                player.play("change_card", player_card=player_card, table_card=table_card)
                break

            # === Option 2: change_hand ===
            elif action == "2":
                player.play("change_hand")
                break
            
            # === Option 3: pass ===
            elif action == "3":
                player.play("pass")
                break

            # === Option 4: tap ===
            elif action == "4":
                player.play("tap")
                break

        # Handle round progression
        if self.last_lap:
            self.turns_left -= 1
            print(f"Final round! {self.turns_left} turns left.")
  
    def new_round(self) -> None:
        print("\n=== 🔁 STARTING NEW ROUND ===")
        
        ranks = ["A"] + [str(n) for n in range(2, 11)] + ["J", "Q", "K"]
        
        if self.round > 0:    
            self.wildcard_rank = ranks[(self.round % len(ranks))-1]    
            print(f"This round the wildcard rank is {self.wildcard_rank}")
        else:
            print(f"No wildcard this round.")
            

        self.last_lap = False
        self.table_visible = False
        self.turns_left = len(self.active_players)
        for player in self.active_players:
            player.clear_cards()
        self.table_cards = []
        
        self.shuffle()
        self.deal()

        print(f"Players in round: {[p.name for p in self.active_players]}")

        # Infinite turn loop
        current_index = 0
        turns_played = 0
        while True:
            player = self.active_players[current_index]
            
            if self.last_lap and self.turns_left <= 0:
                print(f"\n=== {player.name}'s turn ===")
                loser = self.determine_loser()
                print(f"\n🏁 Round over! {loser.name} loses this round.")
                # You could reduce life here, e.g.:
                loser.lives -= 1
                print(f"\n{loser.name} has {loser.lives} left.")
                if loser.lives <= 0:
                    print(f"💀 {loser.name} is out of the game!")
                    self.active_players.remove(loser)
                break
            
            self.play_turn(player)
            turns_played += 1
            
            if not self.table_visible and turns_played >= len(self.active_players):
                self.table_visible = True
                print("\n👁️ The table is now visible to all players!")

            # Advance to next player
            current_index = (current_index + 1) % len(self.active_players)
        
    def start_game(self):
        print("🎮 Game start!")
        while len(self.active_players) > 1:
            self.new_round()
            self.round +=1
        print(f"🏆 {self.active_players[0].name} wins the game!")

        
        
def main():
    
    player1 = Player('Aria')
    player2 = Player('Ana')
    player3 = Player('Edmundo')
    
    game = Game()
    game.new_game([player1,player2,player3])
    game.start_game()
    
if __name__ == '__main__':
    main()
        
        
    


    