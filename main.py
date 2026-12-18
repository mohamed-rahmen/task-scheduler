from task import Task
from exceptions import InvalidTaskStateError
task1 = Task("task1",10,3,None)
task2 = Task("task2",10,3,None)
task3 = Task("task3",10,3,None)

print(task1.status)
task1.start()
print(task1.status)
task1.complete()
print(task1.status)
task2.start()
task2.fail()
print(task2.status)
try:
    task3.complete()
except InvalidTaskStateError as e:
    print(e)
print(task3.status)