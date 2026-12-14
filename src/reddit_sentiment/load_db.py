from dotenv import load_dotenv
import os
import psycopg
import orjson
from datetime import datetime,timezone

load_dotenv()

sql_connection_string=os.getenv("DB_CONNECTION_STRING")
posts_path=os.getenv("POSTS_PATH")
comments_path=os.getenv("COMMENT_PATH")

def create_tables(cur):
    cur.execute("SELECT schemaname,tablename FROM pg_catalog.pg_tables WHERE schemaname NOT IN ('pg_catalog','information_schema')")
    if cur.fetchone()!=None:
        return
    else:
        cur.execute("""
            CREATE TABLE comments (
                author TEXT,
                subreddit TEXT,
                id TEXT,
                created TIMESTAMPTZ,
                score INT,
                is_submitter TEXT,
                num_reports TEXT,
                body TEXT,
                parent TEXT,
                link_id TEXT
            );
            CREATE TABLE posts (
                author TEXT,
                subreddit TEXT,
                id TEXT,
                created TIMESTAMPTZ,
                score INT,
                title TEXT,
                selftext TEXT
            );

                    """

        ) #creates tables

def clean_text(val):
    if val is None:
        return None
    return str(val).replace("\x00","")

def load_comments(cur):
    load_count=0
    copy_sql="COPY comments (author,subreddit,id,created,score,is_submitter,num_reports,body,parent,link_id) FROM STDIN"
    with open(comments_path,"rb") as f , cur.copy(copy_sql) as copy:
        for line in f:
            row=orjson.loads(line)
            link_id=row.get("link_id") or ""
            parent_id=row.get("parent") or ""
            post_id = link_id[3:] if link_id.startswith("t3_") else link_id or None
            parent_comment_id = parent_id[3:] if parent_id.startswith("t1_") else None

            copy.write_row((
                clean_text(row.get("author")),
                clean_text(row.get("subreddit")),
                clean_text(row.get("id")),
                datetime.fromtimestamp((row.get("created") or 0),tz=timezone.utc),
                int(row.get("score") or 0),
                clean_text(row.get("is_submitter")),
                clean_text(row.get("num_reports")),
                clean_text(row.get("body")),
                clean_text(parent_comment_id),
                clean_text(post_id)
            ))
            load_count+=1
            if load_count%100000==0:
                print(f"finished loading {load_count} comments")

        print(f"finished loading {load_count} comments")


def load_posts(cur):
    load_count=0
    copy_sql="COPY posts (author,subreddit,id,created,score,title,selftext) FROM STDIN"
    with open(posts_path,"rb") as f , cur.copy(copy_sql) as copy:
        for line in f:
            row=orjson.loads(line)
            copy.write_row((
                clean_text(row.get("author")),
                clean_text(row.get("subreddit")),
                clean_text(row.get("id")),
                datetime.fromtimestamp((row.get("created") or 0),tz=timezone.utc),
                int(row.get("score") or 0),
                clean_text(row.get("title")),
                clean_text(row.get("selftext"))
            ))
            load_count+=1
            if load_count%100000==0:
                print(f"finished loading {load_count} posts")

        print(f"finished loading {load_count} posts")

def create_index(cur):
    cur.execute("""
        ALTER TABLE posts    ADD PRIMARY KEY (id);
        ALTER TABLE comments ADD PRIMARY KEY (id);

        CREATE INDEX idx_comments_post_id   ON comments (post_id);
        CREATE INDEX idx_comments_parent_id ON comments (parent);

        ANALYZE posts;
        ANALYZE comments;
    """)
    print("Indexes built and tables analyzed.")

def load():
    with psycopg.connect(sql_connection_string) as conn:
        with conn.cursor() as cur:
            create_tables(cur)
            cur.execute("SELECT NOT EXISTS (SELECT 1 FROM comments)")
            is_table_empty=cur.fetchone()[0]
            if is_table_empty==True:
                load_posts(cur)
                load_comments(cur)
                conn.commit()
                create_index(cur)

            conn.commit()

if __name__=="__main__":
    load()

