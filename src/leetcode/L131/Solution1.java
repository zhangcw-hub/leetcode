package leetcode.L131;

import java.util.ArrayList;
import java.util.List;

class Solution1 {

    List<List<String>> res = new ArrayList<>();
    List<String> curr = new ArrayList<>();

    public List<List<String>> partition(String s) {
        backTrack(s,0);
        return res;
    }

    private void backTrack(String s, int start) {
        if (start==s.length()){
            res.add(new ArrayList<>(curr));
            return;
        }
        for (int i = start; i < s.length(); i++) {
            if (judge(s, start, i)) {
                curr.add(s.substring(start, i + 1));
                backTrack(s,i+1);
                curr.remove(curr.size() - 1);
            }
        }

    }

    //判断是否是回文串
    private Boolean judge(String s, int i, int j) {
        while (i < j) {
            if (s.charAt(i) == s.charAt(j)) {
                i++;
                j--;
            } else {
                return false;
            }
        }
        return true;
    }
}