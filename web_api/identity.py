from __future__ import annotations
import hashlib, hmac, secrets, sqlite3, time, uuid
from contextlib import contextmanager
from pathlib import Path
from collections.abc import Iterator

class IdentityStore:
    """Local bearer identity and project ownership registry; only token hashes persist."""
    def __init__(self, workspace: Path, bootstrap_token: str = ""):
        self.path=Path(workspace)/"control"/"identity.sqlite3"
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.bootstrap_token=bootstrap_token
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
            CREATE TABLE IF NOT EXISTS principals(principal_id TEXT PRIMARY KEY,role TEXT NOT NULL CHECK(role IN ('admin','user')),created_at REAL NOT NULL,disabled INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS access_tokens(token_hash TEXT PRIMARY KEY,principal_id TEXT NOT NULL REFERENCES principals(principal_id),label TEXT NOT NULL,created_at REAL NOT NULL,revoked_at REAL);
            CREATE TABLE IF NOT EXISTS projects(project_id TEXT PRIMARY KEY,owner_id TEXT NOT NULL REFERENCES principals(principal_id),name TEXT NOT NULL,created_at REAL NOT NULL,archived INTEGER NOT NULL DEFAULT 0);
            CREATE INDEX IF NOT EXISTS idx_projects_owner ON projects(owner_id,created_at);
            """)
            db.execute("INSERT OR IGNORE INTO principals(principal_id,role,created_at) VALUES('bootstrap-admin','admin',?)",(time.time(),))
            db.execute("INSERT OR IGNORE INTO projects(project_id,owner_id,name,created_at) VALUES('default','bootstrap-admin','Default project',?)",(time.time(),))
            db.commit()
    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        db=sqlite3.connect(self.path,timeout=10)
        try:
            db.row_factory=sqlite3.Row
            db.execute("PRAGMA busy_timeout=10000")
            yield db
        finally:
            db.close()
    @staticmethod
    def _digest(token): return hashlib.sha256(token.encode("utf-8")).hexdigest()
    def authenticate(self,token):
        if self.bootstrap_token and hmac.compare_digest(token,self.bootstrap_token): return {"principal_id":"bootstrap-admin","role":"admin"}
        if not token or len(token)>512: return None
        with self._connect() as db:
            row=db.execute("SELECT p.principal_id,p.role FROM access_tokens t JOIN principals p ON p.principal_id=t.principal_id WHERE t.token_hash=? AND t.revoked_at IS NULL AND p.disabled=0",(self._digest(token),)).fetchone()
        return {"principal_id":row["principal_id"],"role":row["role"]} if row else None
    def issue_token(self,principal_id,role,label):
        if not isinstance(principal_id,str) or not principal_id or len(principal_id)>100: raise ValueError("principal_id must contain 1-100 characters")
        if role not in {"admin","user"}: raise ValueError("role must be admin or user")
        if not isinstance(label,str) or not label.strip() or len(label)>100: raise ValueError("label must contain 1-100 characters")
        token="cstudio_"+secrets.token_urlsafe(36); now=time.time()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO principals(principal_id,role,created_at) VALUES(?,?,?) ON CONFLICT(principal_id) DO UPDATE SET role=excluded.role,disabled=0",(principal_id,role,now))
            db.execute("INSERT INTO access_tokens(token_hash,principal_id,label,created_at) VALUES(?,?,?,?)",(self._digest(token),principal_id,label.strip(),now)); db.commit()
        return token
    def revoke_token(self,token):
        with self._connect() as db:
            cur=db.execute("UPDATE access_tokens SET revoked_at=? WHERE token_hash=? AND revoked_at IS NULL",(time.time(),self._digest(token)))
            db.commit()
            return cur.rowcount==1
    def create_project(self,owner_id,name):
        if not isinstance(name,str) or not name.strip() or len(name.strip())>120: raise ValueError("Project name must contain 1-120 characters")
        result={"project_id":str(uuid.uuid4()),"owner_id":owner_id,"name":name.strip(),"created_at":time.time()}
        with self._connect() as db:
            db.execute("INSERT INTO projects(project_id,owner_id,name,created_at) VALUES(?,?,?,?)",(result["project_id"],owner_id,result["name"],result["created_at"]))
            db.commit()
        return result
    def get_project(self,project_id):
        with self._connect() as db:
            row=db.execute("SELECT project_id,owner_id,name,created_at,archived FROM projects WHERE project_id=?",(project_id,)).fetchone()
        return dict(row) if row else None
    def list_projects(self,principal):
        with self._connect() as db:
            if principal["role"]=="admin": rows=db.execute("SELECT project_id,owner_id,name,created_at,archived FROM projects WHERE archived=0 ORDER BY created_at").fetchall()
            else: rows=db.execute("SELECT project_id,owner_id,name,created_at,archived FROM projects WHERE owner_id=? AND archived=0 ORDER BY created_at",(principal["principal_id"],)).fetchall()
        return [dict(row) for row in rows]
    def authorize_project(self,principal,project_id):
        p=self.get_project(project_id)
        return bool(p and not p["archived"] and (principal["role"]=="admin" or p["owner_id"]==principal["principal_id"]))
    def authorize_job(self,principal,job,project_id=None):
        if principal["role"]=="admin": return bool(job)
        return bool(job and project_id and job.get("owner_id")==principal["principal_id"] and job.get("project_id")==project_id)
