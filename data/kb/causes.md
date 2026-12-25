# Kinds of causes behind tests that fail now and then

This list helps to put a guess into words. It is never an answer.

- **Something another test left behind.** A changed setting, a patched function, a reloaded module, a filled cache. The test fails after that one and passes alone.
- **Clock or time zone.** A date is wrong, a duration is negative or huge, or it only fails around midnight or outside UTC.
- **Fixed port.** "Address already in use", or a connection to the wrong server.
- **Two workers, one file.** Two processes write the same file, folder or database.
- **Hash order.** Sets and older dictionaries come out in another order in every run.
- **Slow machine.** A limit that is too tight: a timeout, a ratio of two times, a race.
- **Network.** A name that does not resolve, an answer that comes late.
