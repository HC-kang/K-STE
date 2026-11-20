import sys
p=sys.argv[1]; s=open(p).read()
old=' | "**원인**" 아래에 "- 아직 모릅니다."를 쓴다. |'
assert old in s
s=s.replace(old,' 표 칸과 목록 항목에 문장이 여럿이면 문장마다 줄을 바꾼다(표 칸은 `<br>`). |  |')
open(p,'w').write(s); print(len(s.split('---',2)[2]))
s=open(p).read(); t=' 사실이 "번역 30쪽 검수, 오류 2건 수정"이면 "번역 검수를 마쳤습니다" 대신 "번역 30쪽을 검수했고 오류 2건을 고쳤습니다"라고 쓴다. '
assert t in s; s=s.replace(t,' '); open(p,'w').write(s); print(len(s.split('---',2)[2]))
