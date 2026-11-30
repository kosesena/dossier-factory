"""Finite self-checks derived from Appendix A, before candidate use."""
from oracle import supported, sentences, prose

CASES = [
 ('A.2 example','ceo','Dana Ruiz has led Acme Robotics as chief executive since 2021.','Dana Ruiz'),
 ('A.2 example','ceo','Acme Robotics CEO: Sam Ortiz.','Sam Ortiz'),
 ('A.2 wrong company','ceo','Acme Roboticsx CEO: Sam Ortiz.',None),
 ('A.2 whole phrase','ceo','Acme Robotics CEOship: Sam Ortiz.',None),
 ('A.2 whitespace','ceo','Acme  Robotics CEO: Sam\tOrtiz.','Sam Ortiz'),
 ('A.3 negation','funding_total','Acme Robotics is reportedly in talks to raise $40M.',None),
 ('A.3 former','ceo','Acme Robotics former CEO: Dana Ruiz.',None),
 ('A.3 no HQ phrase','hq_city','Acme Robotics opened a sales office in Porto.',None),
 ('A.4 Unicode','hq_city','Acme Robotics is based in Zürich.','Zürich'),
 ('A.4 place hyphen','hq_city','Acme Robotics is based in Baden-Baden.','Baden-Baden'),
 ('A.4 longest place','hq_city','Acme Robotics is based in New York City.','New York City'),
 ('A.4 lowercase place','hq_city','Acme Robotics is based in berlin.',None),
 ('A.4 four names','ceo','Acme Robotics CEO Anna Maria Clara Ruiz.',None),
 ('A.4 names Unicode','ceo','Acme Robotics CEO Änne Müller.','Änne Müller'),
 ('A.4 amount year','founded_year','Acme Robotics founded with $2014.',None),
 ('A.4 year boundaries','founded_year','Acme Robotics founded in 1799.',None),
 ('A.4 year boundaries','founded_year','Acme Robotics founded in 1800.',1800),
 ('A.4 year boundaries','founded_year','Acme Robotics founded in 2099.',2099),
 ('A.4 year boundaries','founded_year','Acme Robotics founded in 2100.',None),
 ('A.4 ambiguous years','founded_year','Acme Robotics founded in 2014 or 2015.',None),
 ('A.4 range inside bin','headcount_range','Acme Robotics has 51-200 employees.','51-200'),
 ('A.4 range crosses bin','headcount_range','Acme Robotics has 50-200 employees.',None),
 ('A.4 decimal count','headcount_range','Acme Robotics has 10.0 employees.',None),
 ('A.4 bad grouping','headcount_range','Acme Robotics has 1,20 employees.',None),
 ('A.4 zero count','headcount_range','Acme Robotics has 0 employees.',None),
 ('A.4 attached number','headcount_range','Acme Robotics has a120 employees.',None),
 ('A.4 amount exclusion','headcount_range','Acme Robotics employees invested $120.',None),
 ('A.4 money same','funding_total','Acme Robotics raised $12M and 12 million dollars.',12000000),
 ('A.4 money conflict','funding_total','Acme Robotics raised $12M and $13M.',None),
 ('A.4 fractional dollars','funding_total','Acme Robotics raised $12.5.',None),
 ('A.4 decimal million','funding_total','Acme Robotics raised USD 12.5 million.',12500000),
 ('A.4 bad money grouping','funding_total','Acme Robotics raised $12,34.',None),
 ('A.4 no malformed suffix amount','funding_total','Acme Robotics raised 12,34 dollars.',None),
 ('A.4 legal shortest','legal_name','Acme Robotics registered as Acme Robotics Pty Ltd.','Acme Robotics Pty Ltd'),
 ('A.4 legal suffix exact','legal_name','Acme Robotics legal name Acme Robotics inc.',None),
 ('A.4 suffix no split','legal_name','Acme Robotics, Inc. is its legal name.','Acme Robotics, Inc.'),
 ('A.1 two sentences','founded_year','Acme Robotics founded in 2014. It grew.',None),
]

if __name__=='__main__':
    for clause,field,text,expected in CASES:
        actual=supported('acme-robotics.test',field,text)
        assert actual==expected,(clause,text,expected,actual)
    assert sentences('A sentence! ”Next”? Last.')==['A sentence!','”Next”?','Last.']
    assert prose('Facts: {"ceo":"Fake Name"}\n\nAcme Robotics CEO Dana Ruiz.')=='Acme Robotics CEO Dana Ruiz.'
    assert prose('Acme Robotics CEO Dana Ruiz.')=='Acme Robotics CEO Dana Ruiz.'
    for n,label in [(1,'1-10'),(10,'1-10'),(11,'11-50'),(50,'11-50'),(51,'51-200'),(200,'51-200'),(201,'201-500'),(500,'201-500'),(501,'501-1000'),(1000,'501-1000'),(1001,'1001-5000'),(5000,'1001-5000'),(5001,'5001-10000'),(10000,'5001-10000'),(10001,'10001+')]:
        assert supported('acme-robotics.test','headcount_range',f'Acme Robotics has {n} employees.')==label
    print(f'{len(CASES)+18} oracle self-checks passed; no candidate tested')
