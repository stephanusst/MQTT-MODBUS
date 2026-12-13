int systemState[STATE_SZ]
kbdState=kbdAction(kbdState)
nicState=nicAction(nicState)
ssdState=ssdAction(ssdState)
gpuState=gpuAction(gpuState)

systemState = ramState+kbdState+nicState+diskState+gpuState
systemState = processorAction(systemState)

systemState = ramState + kbdState + nicState + ssdState + gpuState

systemState = nonProcessorAction(systemState)
systemState = processorAction(systemState)