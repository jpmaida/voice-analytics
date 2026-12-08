def align(reference, hypothesis):
    """Levenshtein alignment; ties prefer diagonal, deletion, insertion."""
    n, m = len(reference), len(hypothesis)
    d = [[0]*(m+1) for _ in range(n+1)]
    for i in range(n+1): d[i][0] = i
    for j in range(m+1): d[0][j] = j
    for i in range(1,n+1):
        for j in range(1,m+1):
            d[i][j] = min(d[i-1][j]+1,d[i][j-1]+1,d[i-1][j-1]+(reference[i-1]!=hypothesis[j-1]))
    i,j=n,m
    ops=[]
    while i or j:
        if i and j and d[i][j]==d[i-1][j-1]+(reference[i-1]!=hypothesis[j-1]):
            op='equal' if reference[i-1]==hypothesis[j-1] else 'substitution'
            ops.append(dict(operation=op, reference=reference[i-1], hypothesis=hypothesis[j-1], reference_index=i-1, hypothesis_index=j-1)); i-=1; j-=1
        elif i and d[i][j]==d[i-1][j]+1:
            ops.append(dict(operation='deletion',reference=reference[i-1],hypothesis=None,reference_index=i-1,hypothesis_index=None)); i-=1
        else:
            ops.append(dict(operation='insertion',reference=None,hypothesis=hypothesis[j-1],reference_index=None,hypothesis_index=j-1)); j-=1
    return list(reversed(ops))
