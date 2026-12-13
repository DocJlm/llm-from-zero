"""A second implementation using SQLite joins on the eight fixed records."""
import sqlite3
import unittest
from graph_paths import GRAPH, cases, search


def via_sql(result):
    db = sqlite3.connect(':memory:')
    try:
        db.execute('CREATE TABLE nodes(id TEXT PRIMARY KEY, name TEXT)')
        db.execute('CREATE TABLE edges(idx TEXT PRIMARY KEY, src TEXT, relation TEXT, dst TEXT)')
        db.executemany('INSERT INTO nodes VALUES (?,?)',GRAPH['names'].items())
        db.executemany('INSERT INTO edges VALUES (?,?,?,?)',GRAPH['rows'])
        if result['missing']:
            db.execute("DELETE FROM edges WHERE idx='03'")
        # Both branches keep the intermediate identifiers, even in the unsafe name join.
        return db.execute("""
          WITH pair AS (
            SELECT a.idx AS x, b.idx AS y, b.dst AS endpoint,
                   b.relation AS last, a.dst=b.src AS ok
            FROM edges a JOIN nodes n ON n.id=a.dst
            JOIN nodes m ON CASE WHEN :use_id THEN n.id=m.id ELSE n.name=m.name END
            JOIN edges b ON b.src=m.id
            WHERE a.src='PHOTO' AND a.relation='开设'
          ), paths AS (
            SELECT x,y,'',endpoint,last,ok FROM pair WHERE endpoint IN ('TILE','PINE')
            UNION ALL
            SELECT p.x,p.y,c.idx,c.dst,c.relation,p.ok
            FROM pair p JOIN edges c ON c.src=p.endpoint
            WHERE :depth=3 AND c.dst='EAST'
          )
          SELECT *, (SELECT COUNT(*) FROM edges WHERE dst=paths.endpoint)
                     + (last='上课地点') AS score
          FROM paths
          WHERE :any_kind OR last='上课地点'
          ORDER BY score DESC, x, y
        """,dict(use_id=result['join']=='id', depth=result['hops'],
                  any_kind=not result['require'])).fetchall()
    finally:
        db.close()


class Paths(unittest.TestCase):
    def test_sql(self):
        preset = cases()
        self.assertEqual(len(preset),16)
        for r in preset:
            with self.subTest(settings=list(r.values())[:4]):
                found = via_sql(r)
                expected = [dict(rows=[k for k in keys if k],place=place,score=score,
                                 continuous=bool(ok),supported=bool(ok and last=='上课地点'))
                            for *keys,place,last,ok,score in found]
                self.assertEqual(expected,r['candidates'])
                self.assertEqual([p[3] for p in found if p[-1]==found[0][-1]],r['delivered'])
                withheld = r['missing'] or (r['hops']==3 and not r['require'])
                self.assertEqual(r['answer'],'资料不足' if withheld else '松木教室')

    def test_same_title_different_course(self):
        tied = search()
        self.assertEqual(tied['delivered'],['PINE','TILE'])
        self.assertFalse(tied['candidates'][1]['continuous'])
        self.assertEqual(search('id')['delivered'],['PINE'])

    def test_more_paths_can_hide_the_record(self):
        r = search('id',3)
        self.assertEqual(r['candidates'][0]['rows'],['01','05','06'])
        self.assertTrue(r['candidates'][1]['supported'])
        self.assertEqual(r['answer'],'资料不足')
        self.assertEqual(search('id',3,True)['answer'],'松木教室')

    def test_wrong_class_alone(self):
        r = search('name',3,True,True)
        self.assertEqual(r['delivered'],['TILE'])
        self.assertEqual(r['answer'],'资料不足')
        self.assertEqual(search('id',3,True,True)['candidates'],[])

    def test_bad_input(self):
        for key,hops in [('other',2),('id',1),('name',4)]:
            with self.assertRaises(ValueError):
                search(key,hops)


if __name__ == '__main__':
    unittest.main()
