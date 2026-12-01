a := 0
b := 0
step := 0
next := 0
x := 0
y := 0
a := 0
b := 1
step := 0
L1:
ifFalse step < 8 goto L2
print a
t1 := a + b
next := t1
a := b
b := next
t2 := step + 1
step := t2
goto L1
L2:
x := 1
x_1 := 0
x_1 := 12
print x_1
y := 20
L3:
ifFalse y != 0 goto L4
rem := 0
t3 := x_1 % y
rem := t3
x_1 := y
y := rem
goto L3
L4:
x_2 := 0
x_2 := 8
print x_2
x_3 := false
x_3 := true
print x_3
ifFalse x_3 goto L5
x_4 := 0
x_4 := 100
print x_4
L5:
print x
