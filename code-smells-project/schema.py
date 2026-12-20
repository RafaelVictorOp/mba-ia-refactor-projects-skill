def criar_schema(db):
    with db:
        db.execute("BEGIN IMMEDIATE")
        cursor = db.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS produtos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT,
                descricao TEXT,
                preco REAL,
                estoque INTEGER,
                categoria TEXT,
                ativo INTEGER DEFAULT 1,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT,
                email TEXT,
                senha TEXT,
                senha_hash TEXT,
                tipo TEXT DEFAULT 'cliente',
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        colunas_usuario = {coluna[1] for coluna in db.execute("PRAGMA table_info(usuarios)")}
        if "senha_hash" not in colunas_usuario:
            db.execute("ALTER TABLE usuarios ADD COLUMN senha_hash TEXT")
            # As contas do seed anterior tinham senhas publicadas no código.
            db.execute("""
                UPDATE usuarios SET senha = NULL
                WHERE (email, tipo) IN (VALUES (?, ?), (?, ?), (?, ?))
            """, ("admin@loja.com", "admin", "joao@email.com", "cliente", "maria@email.com", "cliente"))
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pedidos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER,
                status TEXT DEFAULT 'pendente',
                total REAL,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS itens_pedido (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pedido_id INTEGER,
                produto_id INTEGER,
                quantidade INTEGER,
                preco_unitario REAL
            )
        """)
