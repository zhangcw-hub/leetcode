package leetcode.L76;

import java.util.HashMap;
import java.util.Map;

class Solution1 {

    Map<Character, Integer> source = new HashMap<>();
    Map<Character, Integer> target = new HashMap<>();

    public String minWindow(String s, String t) {
        if (s == null || t == null || s.isEmpty() || t.isEmpty() || s.length() < t.length()) return "";
        for (int i = 0; i < t.length(); i++) {
            char c = t.charAt(i);
            source.put(c, source.getOrDefault(c, 0) + 1);
        }
        int ansL=-1,ansR=-1;
        int sLen = s.length();
        int l=0,r=0;
        int len = Integer.MAX_VALUE;
        while (r < sLen) {
            if (source.containsKey(s.charAt(r))) {
                target.put(s.charAt(r), target.getOrDefault(s.charAt(r), 0) + 1);
            }
            while (check() && l <= r) {
                if (l - r + 1 < len) {
                    ansR=r;
                    ansL=l;
                    len=r-l+1;
                }
                if (source.containsKey(s.charAt(l))) {
                    target.put(s.charAt(l), target.getOrDefault(s.charAt(l), 0) - 1);
                }
                l++;
            }
            r++;
        }
        return ansL==-1?"":s.substring(ansL,ansR+1);
    }

    private boolean check() {
        for (Map.Entry<Character, Integer> entry : source.entrySet()) {
            Character c = entry.getKey();
            Integer v = entry.getValue();
            if (target.getOrDefault(c, 0) < v) {
                return false;
            }
        }
        return true;
    }

    public static void main(String[] args) {
        Solution1 solution1 = new Solution1();
        solution1.minWindow("ADOBECODEBANC","ABC");
    }
}