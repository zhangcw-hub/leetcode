package leetcode.L994.L79;

class Solution {
    private int[][] direction=new int[][]{{-1,0},{1,0},{0,-1},{0,1}};
    private boolean res = false;
    public boolean exist(char[][] board, String word) {
        //深度dfs+回溯
        //找到起始字符
        for (int i = 0; i <board.length; i++) {
            for (int j = 0; j < board[0].length; j++) {
                if (board[i][j]==word.charAt(0)) {
                    backTrack(board,word,new StringBuilder(),i,j);
                }
            }
        }
        return res;
    }

    public void backTrack(char[][] board,String word,StringBuilder sb,int i,int j) {
        if (word.equals(sb.toString()) || res) {
            res = true;
            return;
        }
        //上一步和这一步的都需要判断
        if (i < 0 || i >= board.length || j < 0 || j >= board[0].length) {
            return;
        }
        for (int k = 0; k < direction.length; k++) {
            sb.append(board[i][j]);
            int[] currdir = direction[k];
            int curr1 = currdir[0];
            int curr2 = currdir[1];
            backTrack(board, word, sb, i + curr1, j + curr2);
            sb.deleteCharAt(sb.length() - 1);
        }
    }

    public static void main(String[] args) {
        Solution solution = new Solution();
        boolean res=solution.exist(new char[][]{{'A', 'B', 'C', 'E'}, {'S', 'F', 'C', 'S'}, {'A', 'D', 'E', 'E'}},"ABCCED");
        System.out.println(res);
    }
}