      PROGRAM SOMA
      INTEGER N, I, TOTAL
      PRINT *, 'Introduza um numero:'
      READ *, N
      TOTAL = 0
      DO 10 I = 1, N
         TOTAL = TOTAL + I
10    CONTINUE
      PRINT *, 'Soma de 1 ate ', N, ': ', TOTAL
      IF (MOD(TOTAL, 2) .EQ. 0) THEN
         PRINT *, 'O resultado e par'
      ELSE
         PRINT *, 'O resultado e impar'
      ENDIF
      END