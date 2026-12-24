#!/usr/bin/env python3
"""
Generate all 8 English voiceover tracks + 0.000s exact `.timings.json` for EP08 (Toilet Paper)
using Volcengine Doubao TTS 2.0 (`seed-tts-2.0`, `multi_male_audiobookakellostone_v3_uranus_bigtts`).
"""

import os
import sys

sys.path.insert(0, "/Users/hectorhe/万物进化/scripts")
from volc_tts import synthesize_lines_with_exact_timings, get_audio_duration, DEFAULT_EN_SPEAKER

OUT_DIR = "/Users/hectorhe/万物进化/008-厕纸-英文/素材-配音"
os.makedirs(OUT_DIR, exist_ok=True)

ACTS = [
    ("00_Hook", [
        "In ancient Rome, stepping into a public restroom meant sharing one wet sponge on a stick—with every stranger who sat there before you.",
        "Ancient Greeks wiped with jagged shards of broken pottery, sometimes carved with the names of their bitterest enemies.",
        "Early American settlers hung dried corncobs and mail-order catalogs on a wooden nail.",
        "And as late as the 1930s, buying commercial toilet paper carried a horrifying hidden hazard: tiny wooden splinters.",
        "Today, we grab a soft, quilted white roll without giving it a single second of thought.",
        "Yet for almost all of human history, staying clean after using the bathroom was one of civilization's most awkward, painful, and dangerous daily problems.",
        "From communal Roman vinegar buckets and perfumed Chinese imperial sheets to a Victorian marketing crisis and an 1891 patent that settled the over-or-under debate forever—this is the hidden evolution of toilet paper.",
    ]),
    ("01_Act1_AncientTools", [
        "Long before paper existed anywhere on Earth, humans relied on whatever nature left within arm's reach.",
        "Depending on climate and geography, our ancestors reached for broad leaves, damp moss, smooth river stones, snow in the Arctic, and coconut husks or seashells along tropical coasts.",
        "For wandering hunter-gatherers, nature's supply worked well enough—until humans built dense stone cities where leaves and grass vanished behind fortress walls.",
        "In ancient Greece, city dwellers turned to broken ceramic vessels, grinding clay shards into rounded discs called pessoi.",
        "Archaeologists have even uncovered ancient Greek wiping stones scratched with the names of unpopular politicians—turning an ordinary trip to the latrine into a literal act of revenge.",
        "Yet baked clay was still rigid and abrasive, leaving painful scrapes that led to dangerous infections.",
        "So when the Roman Empire built grand marble public latrines seating dozens of citizens shoulder to shoulder, they introduced a softer upgrade: the xylospongium, or tersorium.",
        "It was a natural sea sponge tied firmly to the end of a wooden stick.",
        "After using it, you simply dipped the sponge into a flowing water channel at your feet, or rinsed it in a communal bucket of salty vinegar water, and left it for the next visitor.",
        "The Romans thought it was the height of hygiene—never realizing that a warm, damp shared sponge was a paradise for bacteria and intestinal parasites.",
    ]),
    ("02_Act2_ChinaPaper", [
        "While Europe was still scraping away with clay, rags, and sponges, a quiet revolution was already unfolding thousands of miles to the east.",
        "China had invented papermaking during the Han Dynasty, and by the sixth century, paper had become affordable enough to leave the scholar's desk and enter the bathroom.",
        "In the year 589 AD, Chinese scholar-official Yan Zhitui wrote the earliest surviving record of toilet paper in human history.",
        "In his family instructions, he warned his descendants never to use scrap paper containing quotations from the Five Classics for hygiene—casually proving that using ordinary paper was already standard everyday practice.",
        "Three centuries later, an Arab traveler visiting China in 851 AD was shocked to note that Chinese citizens did not wash with water alone, but wiped themselves cleanly with paper.",
        "By the 1390s, during the Ming Dynasty, the imperial court took hygiene to an astonishing industrial scale.",
        "The Bureau of Imperial Supplies produced over seven hundred thousand large sheets of toilet paper every single year—each measuring roughly two feet by three feet.",
        "For the Emperor's personal household alone, craftsmen made fifteen thousand extra-soft, thick sheets delicately scented with perfume.",
        "Yet outside East Asia, papermaking remained slow, rare, and staggeringly expensive—keeping soft paper completely out of reach for ordinary Westerners for another five hundred years.",
    ]),
    ("03_Act3_CorncobsAndCatalogs", [
        "In medieval and early modern Europe, what you used in the privy instantly revealed your social class.",
        "Wealthy French nobles favored soft wool, lace, or linen scraps—while ordinary peasants made do with hay, straw, hemp rope ends, or old rags.",
        "Across the Atlantic in colonial America, settlers discovered an abundant agricultural byproduct that became a frontier staple: the dried corncob.",
        "Outhouses routinely kept two baskets side by side—one filled with rough red cobs, and another with softer white cobs to finish the job.",
        "Then, in the 18th and 19th centuries, the rise of cheap mass printing handed households a far gentler alternative: free paper catalogs and almanacs.",
        "The Old Farmer's Almanac even punched a neat round hole in its top corner so rural families could hang it directly from a nail on the outhouse wall.",
        "By the late 1800s, the massive thousand-page Sears, Roebuck catalog was practically standard bathroom furniture across rural America.",
        "That clever hack worked brilliantly—until the 1930s, when Sears upgraded its catalog to slick, glossy color pages.",
        "Suddenly, millions of angry farmers wrote in complaining that the shiny new ink smeared and refused to absorb anything at all.",
        "Humanity clearly needed paper engineered specifically for the bathroom—not recycled from shopping guides.",
    ]),
    ("04_Act4_GayettyAndVictorianTaboo", [
        "In 1857, a New York entrepreneur named Joseph Gayetty stepped up with a bold commercial gamble.",
        "He launched the first packaged, factory-made toilet paper in Western history, boldly titled Gayetty's Medicated Paper for the Water Closet.",
        "Crafted from Manila hemp fiber and infused with soothing aloe, it was marketed as a medical remedy to prevent irritation—and Gayetty was so proud of it that he watermarked his own name onto every single sheet.",
        "Yet his revolutionary product flopped hard.",
        "First, it was painfully expensive: five hundred loose flat sheets cost fifty cents, at a time when free Sears catalogs and newspapers were stacked in every hallway.",
        "Second, Gayetty ran straight into a cultural brick wall: Victorian prudishness.",
        "In the 1800s, politely asking a shopkeeper out loud for bathroom paper was considered deeply embarrassing.",
        "Customers refused to say the words at the counter, and store owners hid the packages out of sight.",
        "To break through, the next generation of inventors had to solve both convenience and embarrassment at the exact same time.",
    ]),
    ("05_Act5_PerforatedRollsAndSplinters", [
        "The turning point arrived alongside another life-changing invention: indoor flush plumbing.",
        "Once Victorian homes connected bathrooms to narrow ceramic drainpipes, tossing corncobs, rags, or heavy catalog pages down the toilet caused catastrophic clogs.",
        "In 1890, brothers Clarence and Edward Irvin Scott—founders of the Scott Paper Company—began popularizing thin, dissolvable paper wound neatly onto a cardboard roll.",
        "Because Victorian customers were still too shy to buy it under a famous brand, the Scott brothers cleverly sold unbranded rolls to hotels and drugstores, letting pharmacies slap their own discreet labels on the wrapper.",
        "Just one year later, in 1891, New York businessman Seth Wheeler patented the perforated toilet paper roll—adding tiny dotted tear lines so people wouldn't waste yards of paper with every pull.",
        "Better yet, Wheeler's official 1891 patent drawings clearly show the loose paper hanging over the front of the roll—technically settling history's pettiest household argument more than a century ago.",
        "Yet even after perforated rolls conquered the Western world, one shocking flaw lingered well into the twentieth century.",
        "Early wood-pulp paper mills ground timber so crudely that finished rolls still contained microscopic wood splinters.",
        "It wasn't until 1935 that the Northern Tissue company achieved a breakthrough in pulp refining—proudly advertising the world's first truly splinter-free toilet paper.",
        "The fact that splinter-free was a major selling point tells you everything about how rough early toilet paper really was.",
    ]),
    ("06_Act6_ModernComfortAndTeaser", [
        "Once splinters were finally conquered, paper engineers chased pure comfort.",
        "In 1942, British papermakers introduced two-ply tissue—bonding two whisper-thin sheets together for double the softness and strength.",
        "By the late twentieth century, quilted embossing, recycled bamboo fibers, and high-tech Japanese smart bidets pushed bathroom hygiene into the space age—ironically bringing water cleansing back full circle, minus the shared Roman sponge.",
        "Step back and look at that two-thousand-year chain.",
        "Every fix solved one misery and exposed the next: abrasive clay shards gave way to shared Roman sponges, free glossy catalogs failed to absorb, Victorian loose sheets embarrassed shoppers, and early rolls hid tiny wood splinters until 1935.",
        "So the next time you tear off a soft, splinter-free square without thinking, remember the centuries of trial, error, and quiet desperation rolled into that cardboard tube.",
        "If you enjoy uncovering the hidden evolution of everyday things, subscribe—next time, we're moving from the bathroom stall to the sink, to discover how ancient humans fought bad breath and rotting teeth before toothbrushes existed, from chewed desert twigs to hog-bristle bone brushes.",
    ]),
    ("08_Shorts_EN", [
        "In ancient Rome, public restrooms came with one communal sponge on a stick—shared by every stranger in town!",
        "After using it, you rinsed it in a bucket of salty vinegar water and passed it right along.",
        "Ancient Greeks? They wiped with jagged shards of broken pottery—sometimes scratching their enemies' names onto them first.",
        "Even after commercial toilet paper finally arrived in America, it hid a horrifying flaw that wasn't fixed until 1935.",
        "What tiny, painful danger lurked inside early toilet paper—and which 1891 patent settled the over-or-under debate forever?",
        "Tap below for the full evolution!",
    ]),
]


def main():
    print(f"Using Volcengine EN Speaker: {DEFAULT_EN_SPEAKER}")
    total_long = 0.0
    for name, lines in ACTS:
        mp3_path = os.path.join(OUT_DIR, f"{name}.mp3")
        timings_path = os.path.join(OUT_DIR, f"{name}.timings.json")
        if os.path.exists(mp3_path) and os.path.exists(timings_path) and os.path.getsize(mp3_path) > 10000:
            dur = get_audio_duration(mp3_path)
            print(f"  [SKIP existing] {name}.mp3 ({dur:.2f}s)")
        else:
            print(f"  Synthesizing {name} ({len(lines)} lines)...")
            synthesize_lines_with_exact_timings(
                lines,
                mp3_path,
                timings_path,
                gap_sec=0.16 if name != "08_Shorts_EN" else 0.12,
                speaker=DEFAULT_EN_SPEAKER,
                lang="en",
            )
            dur = get_audio_duration(mp3_path)
            print(f"  -> Done {name}.mp3 ({dur:.2f}s)")
        if name != "08_Shorts_EN":
            total_long += dur
    print(f"\n==> Total Long-Form Audio Duration: {total_long:.2f}s ({int(total_long//60)}:{total_long%60:05.2f})")


if __name__ == "__main__":
    main()
