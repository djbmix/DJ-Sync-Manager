class Adapter:
    id = ""
    label = ""
    process_name = ""   # para detectar si el programa esta abierto
    needs_closed = True # False si escribir con el programa abierto no es peligroso

    def sync(self, playlists: dict, log, run=None) -> str:
        """playlists = {'Backup/House': [rutas...]}. 'run' identifica el backup de esta tanda."""
        raise NotImplementedError

    def existing_top_names(self, path=None) -> set:
        """Nombres de listas raiz que YA existen en el programa y no creo esta app."""
        return set()
