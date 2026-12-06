"""
Autor: team_omd
2023.04.18
library for visualization of current game state
"""
import chess
import chess.svg
import json
import time
import cairosvg


def chess_vis(current_fen_in, last_move=''):
    current_turn_in = 'b'
    full_current_fen = current_fen_in + ' ' + current_turn_in
    chess.STARTING_FEN = full_current_fen
    print(full_current_fen)
    board = chess.Board(full_current_fen)
    print(board)
    if last_move == '':
        board_svg_out = chess.svg.board(board, size=350)
    else:
        last_move_obj = chess.Move.from_uci(last_move)
        board_svg_out = chess.svg.board(board, lastmove=last_move_obj, size=350)

    with open('current_board.svg', 'w') as outputFile:
        outputFile.write(board_svg_out)
    time.sleep(1)
    cairosvg.svg2png(url='current_board.svg', write_to='current_board.png', output_width=1024, output_height=600)


def create_chess_move_and_vis(current_fen_in, prev_fen_in, current_turn_in):
    current_move_in = get_uci(prev_fen_in, current_fen_in, current_turn_in)
    if current_turn_in == 'w':
        prev_turn = 'b'
    else:
        prev_turn = 'w'
    print("prev_turn = ")
    print(prev_turn)
    # init a chess board
    full_prev_fen = prev_fen_in + ' ' + prev_turn
    chess.STARTING_FEN = full_prev_fen
    board = chess.Board(full_prev_fen)

    print(" ")
    print(board)
    print(" ")

    # check the game state:
    if not board.is_valid():
        print("not a valid board!")
    elif board.is_stalemate() or board.is_insufficient_material():
        print("is stalemate!")
    elif board.is_checkmate():
        print("is checkmate!")
    # alternative: board.outcome()

    # check and perform the move
    # toDo: what if current move_in is not identified correctly?
    player_move_obj = None
    if len(current_move_in) == 4:
        player_move_obj = chess.Move.from_uci(current_move_in)
        if player_move_obj not in board.legal_moves:
            print("illegal move")
        move_is_valid=True
    else:
        move_is_valid = False
    # board.push(current_move_obj)

    # init a new chess board
    full_curr_fen = current_fen_in + ' ' + current_turn_in
    chess.STARTING_FEN = full_curr_fen
    board = chess.Board(full_curr_fen)
    print("the new board after player move  is:")
    print(" ")
    print(board)
    print(" ")

    next_moves = list(board.legal_moves)
    # toDo: dont select moves that involve A8...C6
    robot_move_out = next_moves[0]
    is_capture_out = board.is_capture(robot_move_out)

    if move_is_valid and player_move_obj is not None:
        board_svg_out = chess.svg.board(board,
                                        lastmove=player_move_obj,
                                        arrows=[chess.svg.Arrow(robot_move_out.from_square, robot_move_out.to_square,
                                                                color="#0000cccc")],
                                        size=350)
    else:
        board_svg_out = chess.svg.board(board,
                                        arrows=[chess.svg.Arrow(robot_move_out.from_square, robot_move_out.to_square,
                                                                color="#0000cccc")],
                                        size=350)
    with open('current_board.svg', 'w') as outputFile:
        outputFile.write(board_svg_out)
    time.sleep(1)
    cairosvg.svg2png(url='current_board.svg', write_to='current_board.png', output_width=1024, output_height=600)
    # toDo: dimensions? 1024x600

    board.push(robot_move_out)
    new_fen_out = board.board_fen()
    print("the new board after robot move is:")
    print(" ")
    print(board)
    print(" ")

    return robot_move_out.uci(), is_capture_out, new_fen_out


def get_uci(board1_fen, board2_fen, who_moved):
    nums = {1: "a", 2: "b", 3: "c", 4: "d", 5: "e", 6: "f", 7: "g", 8: "h"}
    board1 = chess.Board(board1_fen)
    board2 = chess.Board(board2_fen)

    str_board1 = str(board1).split("\n")
    str_board2 = str(board2).split("\n")
    move = ""
    flip = False
    if who_moved == "w":
        for i in range(8)[::-1]:
            for x in range(15)[::-1]:
                if str_board1[i][x] != str_board2[i][x]:
                    if str_board1[i][x] == "." and move == "":
                        flip = True
                    move += str(nums.get(round(x/2)+1))+str(9-(i+1))
    else:
        for i in range(8):
            for x in range(15):
                if str_board1[i][x] != str_board2[i][x]:
                    if str_board1[i][x] == "." and move == "":
                        flip = True
                    move += str(nums.get(round(x/2)+1))+str(9-(i+1))
    if flip:
        move = move[2]+move[3]+move[0]+move[1]
    return move


if __name__ == '__main__':
    # read the input
    with open('chess_input.json') as f:
        d = json.load(f)
        try:
            current_fen = '7k/8/8/6P1/8/4K3/6B1/8'  # d["current_fen"]
            prev_fen = '7k/8/8/8/6P1/4K3/6B1/8'  # d["prev_fen"]
            current_turn = d["current_turn"]
        except NameError:
            raise "error in chess vis. Unable to read the input file!"
    # chess_vis(current_fen)
    next_move, is_capture, new_fen = create_chess_move_and_vis(current_fen, prev_fen, current_turn)
    print(next_move)

