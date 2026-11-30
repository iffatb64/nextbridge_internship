import math
import random

class Player:
    def __init__(self,letter):
        #letter is x or o
        self.letter=letter
        
        # for moving every player to get their next move 
    def get_mov(self,game):
       pass
   
class RandomComputerPlayer(Player):
    def __init__(self, letter):
        super().__init__(letter)

    def get_mov(self,game):
        square = random.choice(game.available_moves())
        return square
       
    
class HumanPlayer(Player):
    def __init__(self, letter):
        super().__init__(letter)
    
    def get_mov(self,game):
        valid_square = False
        val= None
        while not valid_square:
            
            square = input(self.letter + '\'s turn. Input move(0-8): ' )
            # value in the borad check if it is not integer and  spot
            # is not available then put an invalid errror    try:
            try:
                val=int(square)
                if val not in game.available_moves():
                    raise ValueError
                valid_square = True
            except ValueError:
                print("Invalid Try again ")
                
        return val
                
                
                
            