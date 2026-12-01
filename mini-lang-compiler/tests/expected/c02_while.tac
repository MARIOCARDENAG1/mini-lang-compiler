i := 0
acc := 0
i := 1
acc := 0
L1:
ifFalse i <= 5 goto L2
t1 := acc + i
acc := t1
t2 := i + 1
i := t2
goto L1
L2:
print acc
L3:
ifFalse false goto L4
acc := 999
goto L3
L4:
print acc
i := 3
L5:
ifFalse i > 0 goto L6
print i
t3 := i - 1
i := t3
goto L5
L6:
