matrix = [[0, 0] for _ in range(2)]
alias = matrix[0]
alias[1] = 9
print(matrix)
print(matrix[0] is matrix[1])
