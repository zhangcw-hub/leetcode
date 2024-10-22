package leetcode.L17;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

class Solution1 {
    List<String> res = new ArrayList<>();

    public List<String> letterCombinations(String digits) {
        if (digits == null || digits.length() == 0) {
            return res;
        }
        String[] numString = {"", "", "abc", "def", "ghi", "jkl", "mno", "pqrs", "tuv", "wxyz"};
        backTracking(digits, numString, 0);
        return res;
    }

    StringBuilder sb = new StringBuilder();

    private void backTracking(String digits, String[] numString, int index) {
        if (index == digits.length()) {
            res.add(sb.toString());
            return;
        }
        String currStr = numString[digits.charAt(index) - '0'];
        for (int i = 0; i < currStr.length(); i++) {
            sb.append(currStr.charAt(i));
            backTracking(digits, numString, index+1);
            sb.deleteCharAt(sb.length() - 1);
        }
    }

}