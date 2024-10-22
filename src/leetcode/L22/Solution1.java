package leetcode.L22;

import java.util.ArrayList;
import java.util.List;

class Solution1 {
    private List<String> res = new ArrayList<>();
    private StringBuilder sb = new StringBuilder();

    public List<String> generateParenthesis(int n) {
        //生成所有可能的括号，判断其有效性
        backTrack(0, 0, n);
        return res;
    }

    private void backTrack(int left, int right, int n) {
        if (sb.length() == 2 * n) {
            res.add(sb.toString());
            return;
        }
        if (left < n) {
            sb.append('(');
            backTrack(left + 1, right, n);
            sb.deleteCharAt(sb.length() - 1);
        }
        if (right < left) {
            sb.append(')');
            backTrack(left, right + 1, n);
            sb.deleteCharAt(sb.length() - 1);
        }
    }

}