# Tolu Adeleye
# CS170 Project 1 - Eight Puzzle Solver
# Implementation of UCS and A* with different heuristics

import heapq
import argparse
import sys
from typing import List, Tuple, Dict, Optional

# i am Using tuple to represent the board state becimmutable and hashable
Board = Tuple[int, ...]

# Goal state I'm trying to reach
GOAL_STATE = (1, 2, 3, 4, 5, 6, 7, 8, 0)

# Precompute goal positions for each tile (makes heuristic calculation faster)
GOAL_POSITIONS = {}
for idx, tile_num in enumerate(GOAL_STATE):
    row = idx // 3
    col = idx % 3
    GOAL_POSITIONS[tile_num] = (row, col)


def print_board(board):
    """Pretty print the board state"""
    result = []
    for row_idx in range(3):
        row_vals = []
        for col_idx in range(3):
            tile = board[row_idx * 3 + col_idx]
            if tile == 0:
                row_vals.append('b')  # 'b' for blank
            else:
                row_vals.append(str(tile))
        result.append(' '.join(row_vals))
    return '\n'.join(result)


def get_successors(board):
    """
    Generate all valid next states from current board.
    Blank can move up, down, left, or right (if not on edge)
    """
    blank_idx = board.index(0)
    blank_row = blank_idx // 3
    blank_col = blank_idx % 3
    
    moves = []
    
    if blank_row > 0:
        moves.append(blank_idx - 3)
    
    if blank_row < 2:
        moves.append(blank_idx + 3)
    
    if blank_col > 0:
        moves.append(blank_idx - 1)
    
    # try moving blank right
    if blank_col < 2:
        moves.append(blank_idx + 1)
    
    next_states = []
    for swap_idx in moves:
        new_board = list(board)
        new_board[blank_idx], new_board[swap_idx] = new_board[swap_idx], new_board[blank_idx]
        next_states.append(tuple(new_board))
    
    return next_states


def check_solvable(board):
    """
    Check if puzzle is solvable by counting inversions.
    For 8-puzzle, solvable if inversion count is even.
    """
    tiles = [t for t in board if t != 0]
    
    inversions = 0
    for i in range(len(tiles)):
        for j in range(i + 1, len(tiles)):
            if tiles[i] > tiles[j]:
                inversions += 1
    
    return inversions % 2 == 0


#  HEURISTICs

def uniform_cost_heuristic(board):
    """h(n) = 0, so this becomes uniform cost search"""
    return 0


def misplaced_tile_heuristic(board):
    """Count how many tiles are not in their goal position"""
    count = 0
    for i in range(9):
        tile = board[i]
        if tile != 0 and tile != GOAL_STATE[i]:
            count += 1
    return count
        
    # Manhattan distance = |x1 - x2| + |y1 - y2|


def manhattan_distance_heuristic(board):
    """Sum of Manhattan distances for each tile from its goal"""
    total_dist = 0
    for i in range(9):
        tile = board[i]
        if tile == 0:
            continue
        
        current_row = i // 3
        current_col = i % 3
        goal_row, goal_col = GOAL_POSITIONS[tile]
        
        total_dist += abs(current_row - goal_row) + abs(current_col - goal_col)
    
    return total_dist

# Euclidean distance = sqrt((x1-x2)^2 + (y1-y2)^2)
def euclidean_distance_heuristic(board):
    """Sum of straight-line Euclidean distances for each tile"""
    total_dist = 0.0
    for i in range(9):
        tile = board[i]
        if tile == 0:
            continue
        
        current_row = i // 3
        current_col = i % 3
        goal_row, goal_col = GOAL_POSITIONS[tile]
        
        row_diff = current_row - goal_row
        col_diff = current_col - goal_col
        dist = (row_diff ** 2 + col_diff ** 2) ** 0.5
        total_dist += dist
    
    # Round to int since we need integer f-values for comparison
    return round(total_dist)


#  SEARCH NODE CLASS 

class SearchNode:
    """Represents a node in the search tree"""
    
    # Counter for tie-breaking (makes ordering deterministic)
    node_counter = 0
    
    def __init__(self, board, g_cost, h_cost, parent=None):
        self.board = board
        self.g = g_cost  
        self.h = h_cost
        self.f = g_cost + h_cost  
        self.parent = parent
        
        # This part is for deterministic ordering in priority queue
        self.id = SearchNode.node_counter
        SearchNode.node_counter += 1
    
    def __lt__(self, other):
        # Basically Priority queue will pop smallest f first, but If f values are equal, use h to break tie (prefer higher h)and if still equal, use id for deterministic ordering
        if self.f != other.f:
            return self.f < other.f
        if self.h != other.h:
            return self.h > other.h  # Higher h is better
        return self.id < other.id
    
    def get_path(self):
        """Trace back from goal to start to get solution path"""
        path = []
        current = self
        while current is not None:
            path.append(current.board)
            current = current.parent
        path.reverse()
        return path


#  SEARCH FUNCTION 

def solve_puzzle(start_board, heuristic_func, algorithm_name, show_trace=True, show_parent=False):
    """
    Generic A* search that works for all heuristics
    (UCS is just A* with h(n) = 0)
    """
    
    if set(start_board) != set(range(9)):
        print("Error: Board must contain digits 0-8 exactly once", file=sys.stderr)
        return None, {"expanded": 0, "max_queue": 0, "depth": None}
    
    if not check_solvable(start_board):
        print("Error: This puzzle configuration is not solvable", file=sys.stderr)
        return None, {"expanded": 0, "max_queue": 0, "depth": None}
    
    h_start = heuristic_func(start_board)
    start_node = SearchNode(start_board, 0, h_start)
    
    frontier = [start_node]
    heapq.heapify(frontier)
    
    # Track best g-cost to each state (for graph search)
    visited = {start_board: 0}
    
    nodes_expanded = 0
    max_queue_size = 1
    
    if show_trace:
        print(f"\n{'='*50}")
        print(f"{algorithm_name}")
        print(f"{'='*50}\n")
        print("Initial State:")
        print(print_board(start_board))
        print()
    
    # Main search loop
    while frontier:
        current_node = heapq.heappop(frontier)
        nodes_expanded += 1
        
        # Print trace if requested
        if show_trace:
            if show_parent and current_node.parent:
                print(f"Expanding node (g={current_node.g}, h={current_node.h}, f={current_node.f})")
                print("Parent state:")
                print(print_board(current_node.parent.board))
                print("Current state:")
                print(print_board(current_node.board))
            else:
                print(f"Expanding state (g={current_node.g}, h={current_node.h}, f={current_node.f})")
                print(print_board(current_node.board))
            print(f"Queue size: {len(frontier)}\n")
        
        # Goal test
        if current_node.board == GOAL_STATE:
            solution_path = current_node.get_path()
            if show_trace:
                print("*** GOAL FOUND ***\n")
            return solution_path, {
                "expanded": nodes_expanded,
                "max_queue": max_queue_size,
                "depth": current_node.g
            }
        
        # Expand current node
        for next_board in get_successors(current_node.board):
            new_g = current_node.g + 1  # Each move costs 1
            
            # Only add if we haven't seen this state or found better path
            if next_board not in visited or new_g < visited[next_board]:
                visited[next_board] = new_g
                new_h = heuristic_func(next_board)
                new_node = SearchNode(next_board, new_g, new_h, current_node)
                heapq.heappush(frontier, new_node)
                
                # Track max queue size
                if len(frontier) > max_queue_size:
                    max_queue_size = len(frontier)
    
    # No solution found
    if show_trace:
        print("Search failed - no solution exists")
    return None, {"expanded": nodes_expanded, "max_queue": max_queue_size, "depth": None}


#  COMMAND LINE  

def parse_arguments():
    parser = argparse.ArgumentParser(description="CS170 Eight Puzzle Solver")
    
    parser.add_argument("--algo", required=True,
                        choices=["ucs", "misplaced", "manhattan", "euclidean"],
                        help="Search algorithm to use")
    
    parser.add_argument("--puzzle", nargs=9, type=int, required=True,
                        help="Nine integers 0-8 representing puzzle (0 = blank)")
    
    parser.add_argument("--quiet", action="store_true",
                        help="Suppress trace output, only show summary")
    
    parser.add_argument("--show-parent", action="store_true",
                        help="Show parent state when expanding nodes")
    
    return parser.parse_args()


def main():
    args = parse_arguments()
    puzzle = tuple(args.puzzle)
    
    # Select heuristic and name based on algorithm choice
    if args.algo == "ucs":
        heuristic = uniform_cost_heuristic
        name = "Uniform Cost Search"
    elif args.algo == "misplaced":
        heuristic = misplaced_tile_heuristic
        name = "A* with Misplaced Tile Heuristic"
    elif args.algo == "manhattan":
        heuristic = manhattan_distance_heuristic
        name = "A* with Manhattan Distance Heuristic"
    elif args.algo == "euclidean":
        heuristic = euclidean_distance_heuristic
        name = "A* with Euclidean Distance Heuristic"
    else:
        print("Unknown algorithm")
        sys.exit(1)
    
    solution, stats = solve_puzzle(puzzle, heuristic, name, 
                                   show_trace=not args.quiet,
                                   show_parent=args.show_parent)
    
    # Print section summary
    print("\n" + "="*50)
    print("SUMMARY")
    print("="*50)
    print(f"Algorithm: {name}")
    print(f"Start: {' '.join(map(str, puzzle))}")
    
    if solution:
        print(f"Solution depth: {stats['depth']} moves")
        print(f"Nodes expanded: {stats['expanded']}")
        print(f"Max queue size: {stats['max_queue']}")
        print(f"\nSolution found in {len(solution)} states:\n")
        for step, board in enumerate(solution):
            print(f"Step {step}:")
            print(print_board(board))
            print()
    else:
        print("No solution found")
        print(f"Nodes expanded: {stats['expanded']}")
        print(f"Max queue size: {stats['max_queue']}")


if __name__ == "__main__":
    main()