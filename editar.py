import sqlite3
con = sqlite3.connect("instance/stockmaster.db")
con.execute("DELETE FROM productos WHERE codigo = 'Ge-409'")
con.commit()
con.close()