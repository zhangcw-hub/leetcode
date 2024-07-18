package LCR剑指.LCR116;

class Solution {
    public int findCircleNum(int[][] isConnected) {
        //dfs
        int n = isConnected.length;
        int province=0;
        boolean[] visited = new boolean[n];
        for (int i = 0; i < n; i++) {
            //把j当做i传进去
            if (!visited[i]) {
                dfs(isConnected, i, visited);
                province++;
            }
        }
        return province;
    }

    private void dfs(int[][] isConnected, int i, boolean[] visited) {
        visited[i] = true;
        for (int j = 0; j < isConnected.length; j++) {
            if (isConnected[i][j] == 1&&!visited[j]) {
                dfs(isConnected, j, visited);
            }
        }
    }
}