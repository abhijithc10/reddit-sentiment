CREATE TABLE comments_parent_post AS
WITH RECURSIVE
base AS(
SELECT 
c.*,
p.title as post_title,
p.selftext as post_body,
pc.body as parent_comment_body
FROM comments AS c
LEFT JOIN posts AS p ON c.link_id=p.id 
LEFT JOIN comments AS pc ON c.parent=pc.id
),
ancestors AS(
SELECT 
b.id AS root_id,
p.parent AS next_parent_id,
p.body AS parent_body,
1 AS depth,
ARRAY[b.id,p.id] AS visited

FROM base b
JOIN comments p ON b.parent=p.id

UNION ALL

SELECT 
a.root_id,
p.parent,
p.body,
a.depth+1,
a.visited||p.id

FROM ancestors AS a
JOIN comments p ON a.next_parent_id=p.id
WHERE depth<10 AND NOT (p.id = ANY(a.visited))

),
parent_chains AS(
SELECT 
root_id,string_agg(parent_body,'; ' ORDER BY depth DESC) AS parent_chain

FROM ancestors
GROUP BY root_id

)

SELECT 
b.*,pc.parent_chain
FROM base b
LEFT JOIN parent_chains pc ON b.id=pc.root_id;

ALTER TABLE comments_parent_post ADD PRIMARY KEY (id);

