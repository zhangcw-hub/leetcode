package leetcode.L51;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;

class Solution1 {
    public List<List<String>> solveNQueens(int n) {
        //使用集合的回溯法
        List<List<String>> res = new ArrayList<>();

        HashSet<Integer> columns = new HashSet<>();

        HashSet<Integer> d1 = new HashSet<>();

        HashSet<Integer> d2 = new HashSet<>();

        int[] queens = new int[n];

        Arrays.fill(queens,-1);

        backTrack(res, new int[n], columns, d1, d2, 0, n);
        return res;
    }

    private void backTrack(List<List<String>> res, int[] queens, HashSet<Integer> columns, HashSet<Integer> d1, HashSet<Integer> d2,int k,int n) {
        //终止条件
        if (k == n) {
            List<String> currAns = generate(queens, n);
            res.add(currAns);
            return;
        }
        for (int i = 0; i < n; i++) {
            if (columns.contains(i)) {
                continue;
            }
            int d1Val = k + i;
            if (d1.contains(d1Val)) {
                continue;
            }
            int d2Val = k - i;
            if (d2.contains(d2Val)) {
                continue;
            }
            queens[k]=i;
            columns.add(i);
            d1.add(d1Val);
            d2.add(d2Val);
            backTrack(res,queens,columns,d1,d2,k+1,n);
            queens[k]=-1;
            columns.remove(i);
            d1.remove(d1Val);
            d2.remove(d2Val);
        }

    }

    private List<String> generate(int[] queens, int n) {
        List<String> currAns = new ArrayList<>();
        for (int i = 0; i < queens.length; i++) {
            char[] chars = new char[n];
            Arrays.fill(chars,'.');
            chars[queens[i]] = 'Q';
            currAns.add(new String(chars));
        }
        return currAns;
    }
}
