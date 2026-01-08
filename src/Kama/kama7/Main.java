package Kama.kama7;

import java.util.Scanner;

public class Main {
  public static void main(String[] args) {
    Scanner sc = new Scanner(System.in);
    int n = sc.nextInt();
    int[] vec = new int[n];
    int[] p = new int[n];
    int presum = 0;
    for (int i = 0; i < n; i++) {
      vec[i] = sc.nextInt();
      presum += vec[i];
      p[i] = presum;
    }

    while (sc.hasNextInt()) {
      int a = sc.nextInt();
      int b = sc.nextInt();
      int sum;
      if (a == 0) {
        sum = p[b];

      } else {
        sum = p[b] - p[a - 1];
      }
      System.out.println(sum);
    }
    sc.close();
  }
}
