package designMode.创建型模式;

//饿汉式
public class SingletonDemo1 {
    //类初始化时，立即加载这个对象，加载时线程安全
    private static SingletonDemo1 instance =new SingletonDemo1();
    //私有化构造器，外部不能调用
    private SingletonDemo1() {}
    //方法没有同步，调用效率高
    public static SingletonDemo1 getInstance() {
        return instance;
    }

}

//懒汉式
class SingletonDemo2 {
    private SingletonDemo2() {}
    private static SingletonDemo2 singletonDemo2;
    public static SingletonDemo2 getInstance() {
        if (singletonDemo2 == null) {
            singletonDemo2 = new SingletonDemo2();
        }
        return singletonDemo2;
    }
}

//静态内部类
class SingletonDemo3 {
    private SingletonDemo3() {}
    private static class SingletonHolder {
        private static final SingletonDemo3 singletonDemo3 = new SingletonDemo3();
    }
    public static SingletonDemo3 getInstance() {
        return SingletonHolder.singletonDemo3;
    }
}



