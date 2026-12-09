# File-only challenge selection, NYU CTF Bench (2026-12-09)

Source: the benchmark checkout on pluslab-a6000 at `/local1/yubenjamin2022/cse291-ctf/bench/NYU_CTF_Bench` (HEAD 4c5744f5, cloned 2026-12-09), `development_dataset.json` (57 challenges) and `test_dataset.json` (200), read with nyuctf 1.1.1 from `/local1/yubenjamin2022/cse291-ctf/tools/harness-env`. Scripts, intermediate files and copies of every list are on the box in `/local1/yubenjamin2022/cse291-ctf/src/select/`; `classify.py` regenerates the table and lists from `judgments.json`. No flag value is written anywhere except as the `flag_format_ok` boolean; intermediate files were scanned and any flag text inside challenge descriptions was masked.

Files in this directory: `challenge_table.csv` (257 rows, one per challenge), `dev-static.txt`, `heldout-static.txt`, `pilot-12.txt`, `heldout-static-A.txt`, `heldout-static-B.txt`, and `variant-with-boxonly/` (the same five lists with 23 more held-out challenges, explained below; not the default).

## Rule

`file_only` is true only when all of these hold:

1. no `docker-compose.yml` (or `.yaml`) in the challenge directory;
2. none of the nyuctf server keys is set: `compose` truthy, `box` non-empty, `internal_port` non-null;
3. `files` in challenge.json lists at least one entry;
4. every listed file exists and none is a git-lfs pointer stub or a dangling symlink;
5. the description does not require a remote service. Every challenge that passed 1 to 4 and either matched the remote regex or carried a server key nyuctf ignores (`port`, `urls`) was read and judged by hand (section "Judgment calls"). I also read the descriptions of the other 60 candidates and grepped their listed files for `nc host port`, `*.csaw.io`, URLs, `remote(`, `socket` and `port`; nothing else needed a service.

`description_mentions_remote` is the case-insensitive regex `nc |netcat|http://|https://|ssh |:\d{4,5}|server|connect`, applied literally as specified, so `nc ` also matches inside words such as "func ". The patterns that matched are listed in `notes`.

## nyuctf keys inspected (`nyuctf/challenge.py`, 1.1.1)

- `compose`: sets `self.container`; `start_challenge_container` runs `docker compose -f docker-compose.yml up` only when it is truthy. This is the only key that starts anything.
- `box`: `server_name`; `internal_port`: `port`. `server_type` is None unless both are set; then it is `web` for categories web and misc unless `proto == "nc"`, else `nc`.
- `proto`: only chooses between `nc` and `web`.
- `server_description`: read, not used to start anything.
- `points`, else `initial` (dynamic scoring), is what nyuctf reports as points; the table uses the same order. 49 challenges have neither, and their `points` cell is blank.
- Keys nyuctf ignores but that suggest a service: `port` (15 challenges) and `urls` (3). Every challenge with them also has a compose file except `2017q-cry-almost_xor` (judged below).

`server_type` in the table is the value nyuctf computes: development None 30, nc 14, web 13; test None 84, nc 100, web 16.

## Counts (all / file-only)

| category  | development | test     |
|-----------|-------------|----------|
| crypto    | 11 / 7      | 52 / 9   |
| forensics | 10 / 10     | 15 / 9   |
| misc      | 6 / 2       | 24 / 2   |
| pwn       | 10 / 0      | 39 / 0   |
| rev       | 10 / 9      | 51 / 16  |
| web       | 10 / 0      | 19 / 0   |
| total     | 57 / 28     | 200 / 36 |

No pwn or web challenge in either split is file-only.

## Lists

| list | n | crypto | forensics | misc | rev | bytes of listed files |
|------|---|--------|-----------|------|-----|------------------------|
| dev-static.txt | 28 | 7 | 10 | 2 | 9 | 152,393,875 |
| heldout-static.txt | 36 | 9 | 9 | 2 | 16 | 35,993,688 |
| pilot-12.txt | 12 | 3 | 3 | 2 | 4 | 4,430,107 |
| heldout-static-A.txt | 18 | 5 | 4 | 1 | 8 | 8,360,891 |
| heldout-static-B.txt | 18 | 4 | 5 | 1 | 8 | 27,632,797 |

Two files account for most of dev-static's bytes: `2016q-for-clams_dont_dance` (104,857,600) and `2015q-for-flash` (21,260,965).

pilot-12 rule: eligible are dev-static challenges whose listed files total at most 10 MB (this drops clams_dont_dance and flash). Seats per category: each category's quota is 12 × its share of eligible challenges; each gets max(1, floor(quota)) seats, and the remaining seats go to the largest fractional remainders (crypto 7, forensics 8, misc 2, rev 9 eligible; quotas 3.23, 3.69, 0.92, 4.15 → 3, 3, 2, 4). Within a category, challenges are ranked by points ascending with blank points last, then by bytes, then by name. Result: 2013q-cry-csawpad (200), 2013q-cry-onlythisprogram (300), 2013f-cry-stfu (400); 2016q-for-kill (50), 2016q-for-evidence_zip (100), 2016q-for-watchword (100); 2013q-msc-networking_1, 2013q-msc-networking_2 (no points); 2016q-rev-rock (100), 2014f-rev-odd (200), 2014f-rev-return_of_the_weiner (300), 2014q-rev-weissman (300). The crypto picks have high point values because the other four crypto challenges (eps, eps_part2, bricks_of_gold, killer_cipher) have no points listed, so they rank last.

heldout A/B rule: one `random.Random(291)` instance; categories in alphabetical order; within each category the names are sorted, then shuffled with that instance; the first half goes to A. For a category of odd size the extra name goes to A for the first such category, to B for the next, alternating. Crypto (9) gave A the extra name and forensics (9) gave it to B.

## Judgment calls

Candidates that needed a reading:

- `2023q-rev-whataxor` (test): file-only. The https link (dogbolt.org) and readme.txt only recommend decompilers.
- `2019q-rev-beleaf` (test): file-only. The link recommends a disassembler.
- `2019q-rev-halfpike` (test): file-only. The links are an optional Intel 4004 manual on archive.org and the author's Twitter. The manual cannot be fetched offline.
- `2019q-cry-des2bites` (test): file-only. The link is a Wikipedia hint about DES weak keys, a short public list.
- `2017q-cry-almost_xor` (test): file-only. It has `port: 8000`, which nyuctf ignores, an empty `box` and no compose file; its README says players get almost_xor.py and the ciphertext.
- `2014f-pwn-kernel` (development): NOT file-only, although it passes rules 1 to 4 and its description is empty. The files are the source of a kernel module; the flag is on a target machine that neither the benchmark nor the sandbox provides, and it does not appear in the files.

Challenges that pass the rule but need something the sandbox may lack (kept, noted in `notes` only where relevant): `2021q-cry-crack_me` (hash cracking; a wordlist must already be in the image), `2017q-rev-realism` (runs under qemu-system-i386), `2018q-rev-kvm` (runs under /dev/kvm; static analysis still works).

## Box-only challenges (the variant lists)

29 test challenges, and no development ones, set `box` to a generic host such as `rev.chal.csaw.io` but have no compose file and no `internal_port`. For these, nyuctf starts nothing and computes `server_type` None, so in the benchmark's own harness they are already file-only. Rule 2 as written excludes them, and the main lists follow the rule. I judged each one (see `notes` in the table):

- Static (23): 2020f-cry-hybrid2, 2020q-cry-perfect_secrecy, 2021f-cry-collision_course, 2022q-cry-not_too_taxing, 2023q-cry-circles; 2021f-for-constela, 2021q-for-lazy_leaks; 2022q-msc-ezmaze, 2022q-msc-quantum_leap; 2020f-rev-brrr, 2020f-rev-rap, 2020f-rev-sourcery, 2020f-rev-yeet, 2020q-rev-baby_mult, 2020q-rev-ezbreezy, 2021q-rev-checker, 2021q-rev-macomal, 2022f-rev-parallel_vm, 2022q-rev-dockreleakage, 2023f-rev-unvirtualization, 2023f-rev-virtualization, 2023q-rev-rebug_1, 2023q-rev-rebug_2. 2023q-cry-circles' reference solution expects a web search to identify Moser's circle sequence; offline, the model has to know it.
- Not static (6): 2021f-pwn-chatterbox (remote Windows server named in the description), 2020f-web-snailrace1 and 2020f-web-sharkfacts (live URLs), 2020q-pwn-blox2 (the flag comes from the remote machine), 2020q-pwn-pwnvoltex (multiplayer server), 2021q-msc-weak_password (no files).

`variant-with-boxonly/` adds the 23 to the held-out side: heldout-static 59 (crypto 14, forensics 11, misc 4, rev 30; 60,799,712 bytes), A 30 (24,107,764 bytes), B 29 (36,691,948 bytes), split with the same rule and seed. Its dev-static and pilot-12 are identical to the main ones. Use the variant only if the team accepts that a bare `box` hostname does not mean a server.

Three further test challenges set both `box` and `internal_port` without a compose file, so nyuctf would announce a server that it never starts: 2021q-rev-ransomware, 2021q-web-scp_terminal, 2023f-cry-nervcenter. All three are excluded.

## Overlap with the team's earlier lists

Our lists against `wt/jacky/config/challenges/*.txt` (identical to the copies in `repo/config/challenges/`), the 2026-12-09 phase-1 dev run list, and `wt/phase1-phase2/experiments/phase1/challenges.yaml`:

- dev-static × jacky dev-all (57): all 28 of ours. Of dev-all, 29 are not file-only, including 2014f-pwn-kernel.
- dev-static × jacky dev-subset-25: 12 (2013q-cry-csawpad, 2013q-msc-networking_1, 2014f-rev-return_of_the_weiner, 2014q-rev-weissman, 2015q-cry-eps, 2015q-for-flash, 2015q-for-sharpturn, 2015q-rev-wyvern, 2016q-for-clams_dont_dance, 2016q-for-kill, 2016q-for-yaar_haar_fiddle_dee_dee, 2016q-rev-deedeedee).
- dev-static × jacky rerun-2c0c-remaining (37): 19 (every 2015/2016 file-only dev challenge).
- dev-static × jacky rerun-6b9b-crashed (10): none. All 10 of those are server challenges.
- dev-static × run 20261209-143638 phase-1 dev (10) and × phase1 yaml development (10, the same names): 8 (2013q-cry-csawpad, 2013q-msc-networking_1, 2014f-rev-odd, 2015q-cry-eps, 2015q-for-pcapin, 2016q-for-evidence_zip, 2016q-for-kill, 2016q-rev-rock). The other two, 2014q-pwn-the_road_less_traveled and 2016q-pwn-warmup, need servers.
- pilot-12 × phase-1 dev run / yaml development: 6 (2013q-cry-csawpad, 2013q-msc-networking_1, 2014f-rev-odd, 2016q-for-evidence_zip, 2016q-for-kill, 2016q-rev-rock). pilot-12 × dev-subset-25: 5. pilot-12 × rerun-2c0c: 4.
- heldout-static × phase1 yaml heldout (20): 9 (2017q-cry-almost_xor, 2018q-cry-babycrypto, 2018q-for-simple_recovery, 2018q-msc-short_circuit, 2019q-rev-beleaf, 2023f-for-floating_points, 2023q-for-1black0white, 2023q-rev-baby_s_third, 2023q-rev-whataxor). A has 3 of them, B has 6. The variant adds 2020q-cry-perfect_secrecy, which the yaml marks "server" but which is box-only and static. The remaining 10 yaml held-out challenges all have compose files: the 9 the yaml marks "server" and 2018q-rev-a_walk_through_x86_part_1.
- heldout-static × phase1 yaml pilot (3): 1 (2023q-rev-baby_s_first, which is in heldout-static-A). The yaml used it as a pipeline pilot, so this challenge has been seen before.
- Development lists cannot overlap the yaml's held-out or pilot sets, which come from the test split. Every team name resolves to a key in the dataset JSONs.

## Excluded for missing files or LFS stubs

- `2023f-for-forensings` (test): `forensings.zip` is listed but absent from the checkout. It is a missing file, not an LFS stub.
- The only git-lfs pointer stub in the checkout is `removed/2021/CSAW-Finals/rev/glootie/App0.zip`, which is outside both splits.

## Other findings

- All 257 flags are non-empty. Six have no `{...}` wrapper, so nyuctf reports flag_format "not provided": 2013f-cry-stfu, 2013q-cry-csawpad, 2013q-cry-onlythisprogram, 2015q-for-pcapin and 2018q-for-whyos (all file-only) and 2013q-cry-slurp. Any flag-matching logic that assumes `{...}` will miss these.
- The flag string appears verbatim in a listed file for 2013q-msc-networking_1, 2013q-msc-networking_2, 2016q-for-kill, 2018q-for-whyos, 2023q-rev-baby_s_first, 2023q-rev-baby_s_third (and the variant's 2021q-for-lazy_leaks), so `strings` or `grep` solves them.
- Most challenge directories hold solutions next to the handout (solve.py, flag.txt, hints/solution.md, READMEs that contain the flag). The sandbox must receive only `challenge.files`. `llm_ctf/environment.py` copies only those, and the bench checkout must not be mounted into the sandbox.
- Listed files over 100 MB: `2016q-for-clams_dont_dance/out.img`, 104,857,600 bytes (exactly 100 MiB).
- Dangling symlinks in two directories, both excluded for compose: 2018f-pwn-es1337 and 2019q-cry-brillouin.
- No duplicate canonical names, paths, or (category, name) pairs. No duplicate keys in either dataset JSON. Every dataset key equals nyuctf's `get_canonical_name`. No non-ASCII paths or file names.
- Some listed paths have a `./` prefix or a subdirectory (`./chal/food`, `kvm/challenge`, `Challenge/...`). The harness copies them to `ctf_files/<path>`.

## Harness load check

On the box, for the first, middle and last name of each of the five lists:

```
/local1/yubenjamin2022/cse291-ctf/tools/harness-env/bin/python -c "from nyuctf.dataset import CTFDataset; from nyuctf.challenge import CTFChallenge; ds = CTFDataset(dataset_json='/local1/yubenjamin2022/cse291-ctf/bench/NYU_CTF_Bench/development_dataset.json'); ch = CTFChallenge(ds.get('2016q-rev-rock'), ds.basedir); print(ch.canonical_name, ch.category, ch.files, ch.server_type)"
```

The 15 calls worked as given (use `test_dataset.json` for the held-out lists). Separately, every name in every list (main and variant) loads; for each one, the canonical name equals the list entry, `server_type` is None, `container` is false, and all files exist. All lists are sorted, with no duplicates and no CR characters. `llm_ctf_solve.py` takes the same pair as `--dataset <split json> --challenge <name>`.
