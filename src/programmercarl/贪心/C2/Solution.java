package programmercarl.贪心.C2;

import java.util.Arrays;

class Solution {
    public int findContentChildren(int[] g, int[] s) {
        Arrays.sort(g);
        Arrays.sort(s);
        int start = 0;
        int count = 0;
        if (g.length == 0 || s.length == 0) {
            return count;
        }
        for (int i = 0; i < s.length&&start<g.length; i++) {
            if (s[i] >= g[start]) {
                start++;
                count++;
            }
        }
        return count;
    }
}