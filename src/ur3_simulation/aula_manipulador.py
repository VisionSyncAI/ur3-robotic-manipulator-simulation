import sim


sim.simxFinish(-1) # fECHA TODAS AS CONECÕES ABERTAS
clientID = sim.simxStart('127.0.0.1', 19999, True, True, 2000, 5)
if clientID == 0:
    print('Conectado a 19999')
    
    returnCode, junta1 = sim.simxGetObjectHandle(clientID, 'UR3_joint1', sim.simx_opmode_blocking)
    returnCode, junta2 = sim.simxGetObjectHandle(clientID, 'UR3_joint2', sim.simx_opmode_blocking)
else:
    print("Não foi possível conectar a 19999")