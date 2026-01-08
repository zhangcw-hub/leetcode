package leetcode.L160;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Set;

/**
 * <p>
 * <p/>
 *
 * @author zhangchengwei1
 * @since 2025/1/9 11:28
 */
public class Solution1 {
    public ListNode getIntersectionNode(ListNode headA, ListNode headB) {
        if (headA==null||headB==null) return null;
        Set<ListNode> set = new HashSet<>();
        while (headA != null) {
            set.add(headA);
            headA = headA.next;
        }
        while (headB != null) {
            if (set.contains(headB)) {
                return headB;
            }
            headB = headB.next;
        }
        return null;
    }
}
