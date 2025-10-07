
prev_context = ['']

def get_prev_context(current_context : str = ''):
    global prev_context
    context = '\n'.join(prev_context)
    prev_context.append(current_context)
    if len(prev_context) > 3:
        prev_context = prev_context[1:]
    return context