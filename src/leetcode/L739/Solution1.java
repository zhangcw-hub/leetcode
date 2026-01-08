package leetcode.L739;

import java.util.Deque;
import java.util.LinkedList;

class Solution1 {
    public int[] dailyTemperatures(int[] temperatures) {
        int[] ans = new int[temperatures.length];
        Deque<Integer> que = new LinkedList<>();
        que.push(0);
        for (int i = 0; i < temperatures.length; i++) {
            if (temperatures[que.peek()] >= temperatures[i]) {
                que.push(i);
            } else {
                while (!que.isEmpty() && temperatures[que.peek()] < temperatures[i]) {
                    ans[que.peek()] = i - que.pop();
                }
                que.push(i);
            }
        }
        return ans;
    }

    public int[] dailyTemperatures1(int[] tems) {
        int[] ans = new int[tems.length];
        Deque<Integer> integerDeque = new LinkedList<>();
        integerDeque.push(0);
        for (int i = 0; i < tems.length; i++) {
            if (tems[integerDeque.peek()] >= tems[i]) {
                integerDeque.push(i);
            } else {
                while (!integerDeque.isEmpty() && tems[integerDeque.peek()] < tems[i]) {
                    ans[integerDeque.peek()] = i - integerDeque.pop();
                }
                integerDeque.push(i);
            }
        }
        return ans;
    }
}