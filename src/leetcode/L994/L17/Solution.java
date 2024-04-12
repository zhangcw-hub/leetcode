package leetcode.L994.L17;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

class Solution {
    Map<Integer, char[]> allDigits = new HashMap<>();
    List<String> res = new ArrayList<>();;
    public List<String> letterCombinations(String digits) {
        if (digits.length()==0) {
            return res;
        }
        //针对每个数字建立list
        for (int i = 0; i < digits.length(); i++) {
            int digitNum=Integer.valueOf(String.valueOf(digits.charAt(i)));
            if(digitNum==9){
                allDigits.put(9, new char[]{'w', 'x', 'y', 'z'});
            }else if (digitNum == 8) {
                allDigits.put(8, new char[]{'t', 'u', 'v'});
            } else if (digitNum == 7) {
                allDigits.put(7, new char[]{'p', 'q', 'r', 's'});
            } else if (digitNum != 9) {
                char[] curr = new char[3];
                for (int j = 0; j < 3; j++) {
                    curr[j] = (char) ('a' + (digitNum - 2)*3 + j);
                }
                allDigits.put(digitNum, curr);
            }
        }
        //遍历list
        backTracking(digits,new StringBuilder(),0);
        return res;
    }

    protected void backTracking(String digits,StringBuilder builder,int start) {
        //根据map来遍历;
        if (builder.length() == digits.length()) {
            res.add(builder.toString());
            return;
        }
        for (int i = start; i < digits.length(); i++) {
            char[] array= allDigits.get(Integer.valueOf(String.valueOf(digits.charAt(i))));
            for (int j = 0; j < array.length; j++) {
                builder.append(array[j]);
                backTracking(digits,builder,i+1);
                builder.deleteCharAt(builder.length()-1);
            }
        }
    }

    public static void main(String[] args) {
        Solution solution = new Solution();
        solution.letterCombinations("23");
    }
}