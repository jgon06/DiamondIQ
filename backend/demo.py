"""Fictional teams and records: never presented as real MLB data."""
DEMO = [dict(id=1001+i, name=name, division=None, wins=w, losses=l, runs_scored=rs, runs_allowed=ra)
        for i, (name,w,l,rs,ra) in enumerate([
            ('Brooklyn Comets', 98,64,810,650), ('Seattle Orcas', 94,68,760,640),
            ('Chicago Sparks', 91,71,740,670), ('Miami Waves', 87,75,715,690),
            ('Denver Peaks', 82,80,740,735), ('Austin Bats', 77,85,665,720),
            ('Boston Harbors', 73,89,640,750), ('Phoenix Sunscreens', 66,96,610,790)])]
