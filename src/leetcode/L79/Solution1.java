package leetcode.L79;

class Solution1 {

    int[][] directions = {{0, 1}, {0, -1}, {1, 0}, {-1, 0}};


    public boolean exist(char[][] board, String word) {
        int h = board.length, w = board[0].length;
        boolean[][] visited = new boolean[h][w];
        for (int i = 0; i < h; i++) {
            for (int j = 0; j < w; j++) {
                boolean flag=check(board, visited, i, j, word, 0);
                if (flag) {//剪枝
                    return true;
                }
            }
        }
        return false;
    }

    private boolean check(char[][] board, boolean[][] visited, int i, int j, String word, int index) {
        if (board[i][j] != word.charAt(index)) {
            return false;
        } else if (index == word.length()-1) {
            return true;
        }
        visited[i][j] = true;
        boolean res=false;
        for (int[] dir : directions) {
            int newi = i + dir[0], newj = j + dir[1];
            if (newi >= 0 && newi < board.length && newj >= 0 && newj < board[0].length) {
                if (!visited[newi][newj]) {
                    boolean flag = check(board, visited, newi, newj, word, index + 1);
                    if (flag) {
                        res = true;
                        break;
                    }
                }
            }
        }
        visited[i][j] = false;
        return res;
    }


}