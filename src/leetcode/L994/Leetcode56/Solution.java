package leetcode.L994.Leetcode56;

class Solution {
    public int[][] merge(int[][] intervals) {
        int intervalsLen = intervals.length;
        int[] tmp = new int[]{};
        boolean flag = false;
        for (int i = 0; i < intervalsLen - 1; i++) {
            for (int j = 0; j < intervalsLen - 1 - i; j++) {
                if (intervals[j][0] > intervals[j + 1][0]) {
                    tmp = intervals[j];
                    flag = true;
                    intervals[j] = intervals[j + 1];
                    intervals[j + 1] = tmp;
                }
            }
            if (!flag) {
                break;
            } else {
                flag = false;
            }
        }
        //System.out.println(intervals);
        //排序完成后，位置合并，
        //对于两个可以合并的，右末大于等于左始，找到两个右末中较大的作为新的右末，
        //无法合并的就是右末小于左始
        int[][] ans = new int[intervalsLen][];
        int lNum = intervals[0][0];
        int rNum = intervals[0][1];
        int k=0;
        for (int i = 1; i < intervalsLen; i++) {
            //能合并
            if (rNum>=intervals[i][0]) {
                rNum = Math.max(rNum, intervals[i][1]);
            }else {//无法合并，新建数组添加到ans中
                int[] currAns=new int[]{lNum,rNum};
                ans[k] = currAns;
                lNum = intervals[i][0];
                rNum = intervals[i][1];
            }
        }
        //太复杂！
        return new int[][]{};
    }

    public static void main(String[] args) {
        Solution solution = new Solution();
        solution.merge(new int[][]{{15,18},{1,3},{2,6},{8,10}});
    }
}