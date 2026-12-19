class User:
    def __init__(self, id=None, username="", password="", role="", name="", email=""):
        self.id = id
        self.username = username
        self.password = password
        self.role = role
        self.name = name
        self.email = email

    def __str__(self):
        return f"{self.id} - {self.username} - {self.role}"