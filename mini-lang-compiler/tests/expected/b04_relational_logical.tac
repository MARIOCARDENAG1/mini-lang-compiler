x := 0
y := 0
res := false
x := 5
y := 8
t1 := x < y
res := t1
print res
t2 := x >= y
res := t2
print res
t3 := x + 3
t4 := t3 == y
res := t4
print res
t5 := x == y
t6 := ! t5
res := t6
print res
t7 := false
if t7 goto L1
t8 := true
ifFalse t8 goto L2
t8 := true
L2:
t7 := t8
L1:
res := t7
print res
t10 := false
if t10 goto L4
t10 := true
L4:
t9 := t10
ifFalse t9 goto L3
t9 := false
L3:
res := t9
print res
