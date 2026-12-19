"""In-process TF-IDF nearest-neighbor dialogue model, fitted once at startup."""
from collections import Counter
from math import log, sqrt
import re

EXAMPLES = {
    'tower': 'signalman|signal operator|signal cabin|reach the man upstairs|speak to the lookout|signals please',
    'carriage': 'passengers|put the girl on the line|railway coach|connect the passenger compartment',
    'ledger': 'station clerk|accountant|night clerk|check the register|read the timetable|look at the manifest',
    'repeat': 'missed that|could not hear you|speak again|once more|say it slower',
    'rewind': 'reverse time|another minute|return to the operator|take me back|wind the clock back',
    'hint': 'stuck|what do I do|lost|give me a clue|instructions',
    'fear': 'scared|afraid|are you frightened|nervous|terrified|panic|is it safe|worried|fear',
    'memory': 'recognize your sister|how would you recognize May|remember me|remember our last call|forget|memories|called before|know your sister',
    'time': 'why midnight|what time is it|why does the clock stop|what happened at midnight|why are we trapped|why does time repeat',
    'comfort': 'trust me|save you|bring you home|I promise|we will make it|I can help|you are not alone',
    'thanks': 'thank you|thanks|much appreciated|grateful',
    'location': 'where are you|describe what you see|look around|what can you see|where am I',
}
# Each row follows the physical switchboard order: Ada, May, Ellis, Iris.
LINES = ('', 'carriage', 'tower', 'ledger')
REPLIES = {
    'fear': ("My hands shake until someone picks up. Keep talking.", "I'm hiding under the seat. The windows keep going black.", "Fear's useful. Keeps a man watching the rails.", "I've written my name down, in case I forget it too."),
    'memory': ("May knocks twice, then once. I'd know her through any wall.", "Ada sewed my initials inside my coat. I trace them in the dark.", "Same fog. Same voice on the wire. Different handwriting on my chart.", "Your name keeps turning up in yesterday's column."),
    'time': ("At midnight the board goes dark. Then your line lights up again.", "The same raindrop keeps climbing back up the glass.", "Minute hand's jammed. The second hand refuses to stop.", "I've dated this page eleven times. The ink never dries."),
    'comfort': ("Then stay with me until the last light goes out.", "I'll keep my coat on. Tell Ada I'm ready.", "Good. I'll hold the signal until you call.", "I'll leave two spaces in the arrivals book."),
    'thanks': ("Thank me when she's home.", "Tell Ada it was you who found me.", "Acknowledged. Keep the line clear.", "I'll put that on the record."),
    'location': ("Blackwater station. Just me, a frayed cord and three little lamps.", "Last carriage. There's frost inside the windows.", "Above platform two. Fog all the way to the river.", "Ticket office. A stack of returns and nobody to collect them."),
}

def features(text):
    words = re.findall('[a-z]+', text.lower())
    counts = Counter()
    for w in words:
        if w in 'a an the you i me is are it to do can please could would my your'.split():
            continue
        counts[w] += 2
        counts.update((' '+w+' ')[i:i+3] for i in range(len(w)))
    return counts

samples = [(label, features(s)) for label, row in EXAMPLES.items() for s in row.split('|')]
df = Counter(k for _, row in samples for k in row)
idf = {k: 1 + log((1+len(samples))/(1+n)) for k,n in df.items()}

def vector(row):
    v = {k:n*idf.get(k,4) for k,n in row.items()}
    norm = sqrt(sum(x*x for x in v.values())) or 1
    return {k:x/norm for k,x in v.items()}

index = [(label,vector(row)) for label,row in samples]

def classify(text):
    query = vector(features(text))
    score,label = max((sum(n*query.get(k,0) for k,n in v.items()),label) for label,v in index)
    return label if score >= .44 else None
