package leetcode.L21;

import java.util.List;

/**
 * <p>
 * <p/>
 *
 * @author zhangchengwei1
 * @since 2025/1/10 12:15
 */
public class Solution1 {
    public ListNode mergeTwoLists(ListNode list1, ListNode list2) {
        ListNode pre = new ListNode(0);
        ListNode dummy=pre;
        while (list1 != null && list2 != null) {
            if (list1.val <= list2.val) {
                dummy.next = list1;
            } else {
                dummy.next = list2;
            }
            dummy = dummy.next;
        }
        dummy.next = list1 == null ? list2 : list1;
        return pre.next;
    }
}
