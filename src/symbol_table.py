class Symbol:
    def __init__(self, name, var_type, is_array=False, size=None):
        self.name = name
        self.var_type = var_type
        self.is_array = is_array
        self.size = size


class SymbolTable:
    def __init__(self):
        self.symbols = {}

    def add_symbol(self, name, var_type, is_array=False, size=None):
        if name in self.symbols:
            raise ValueError(f"Symbol '{name}' already exists in the symbol table.")
        self.symbols[name] = Symbol(name, var_type, is_array, size)

    def get_symbol(self, name):
        return self.symbols.get(name)

    def exists(self, name):
        return name in self.symbols

    def get_type(self, name):
        symbol = self.get_symbol(name)
        if symbol:
            return symbol.var_type
        return None

    def is_array(self, name):
        symbol = self.get_symbol(name)
        if symbol:
            return symbol.is_array
        return False