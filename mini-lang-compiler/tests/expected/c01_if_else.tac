x := 0
y := 0
z := 0
grade := 0
x := 3
y := 9
if x < y goto L1
z := 0
goto L2
L1:
z := 1
L2:
print z
grade := 85
if grade >= 90 goto L3
if grade >= 80 goto L5
if grade >= 70 goto L7
print 0
goto L8
L7:
print 2
L8:
goto L6
L5:
print 3
L6:
goto L4
L3:
print 4
L4:
ifFalse x > 100 goto L9
print 999
L9:
print 42
