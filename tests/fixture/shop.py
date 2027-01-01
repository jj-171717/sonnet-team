def purchase(state, receipt, price):
    if state['coins'] <= price:
        return False
    state['coins'] -= price
    state['items'] += 1
    return True
