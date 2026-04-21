def outer():
    def nested():
        return 1

    fn = lambda: nested()
    return fn()
