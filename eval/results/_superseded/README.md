# Superseded runs (kept, PRD §8.5)

`*-B-run1`: first arm B run in mode S, 30 Nov 2026 22:27–22:52 MYT. 22/40 set, 13/20 control and 11/15 dev issues ended in
`harness_error`: SIE Extract (gliner2-large-v1) returned a server error on every call whose schema carried field descriptions
for some texts (reproduced 4/4 times on #61709; the same schema without descriptions: OK). Fix in commit after this one:
descriptions removed, and a failed Extract call no longer ends the issue. Arm A folders are copies for completeness.
