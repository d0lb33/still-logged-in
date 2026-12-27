# lockstep

One change, every version. A project that ships the same thing for a browser, a Mac, a phone and a PC has two kinds of work after each change: build all of them again, and carry the change over to the code that is written more than once. This tool knows both lists. It says what a change has left behind, builds what is old, and tries it before it takes the place of the one before.

One file, no packages. It needs Node 22 or later and git. The project describes itself in `lockstep.config.mjs`.

## A change, from start to end

    node lockstep.mjs                    what is up to date, and what is not
    node lockstep.mjs diff drawing       what changed in the original since each copy agreed with it
    ...carry it over by hand...
    node lockstep.mjs agree drawing      runs the proof; if it passes, both count as the same again
    node lockstep.mjs make               makes every version that is behind, and tries it
    node lockstep.mjs check              for scripts: exit 1 while a copy is behind

`make page app` makes only those, with what they are made from. `make --quick` leaves the trying out; the next `make` without it does it. `status --source origin/main` holds the copies against another branch, before anybody merges it, and says how many lines there are to carry over.

## The config

```js
export default {
  name: 'Sample',
  out: 'build/lockstep',                 // logs, versions being made, and the ones before
  atOnce: 2,                             // how many versions are made beside each other

  versions: {
    page: { title: 'Page', from: ['src/**', '!src/**/*.md'], make: 'npm run build -- --out "{out}"', try: 'npm run smoke -- "{out}"', gives: 'dist/page.html' },
    app: { title: 'App', after: 'page', from: 'app/**', make: 'app/build.sh "{page}"', gives: 'dist/Sample.app',
      needs: ['xcodegen', { file: '/Applications/Xcode.app', help: 'needs Xcode' }] },
  },

  twins: {
    drawing: { title: 'Drawing', source: 'src/draw.ts', copies: {
      app: { title: 'App', files: 'app/Draw.swift', proof: 'node test/pictures.mjs app' },
    } },
  },

  made: {
    table: { title: 'Table', from: 'src/table.ts', gives: 'app/table.json', by: 'node tools/table.mjs' },
  },

  whole: ['src/*.ts'],
}
```

**versions** are what is given to people. `from` are the files it is made of, `after` the versions it is made from. If `make` mentions `{out}`, it is made to one side, `try` runs, and only then does it take its place; the one before is kept in `<out>/before/`. Without `{out}` the command puts it in place by itself. `needs` says what a computer must have: a command, `file` or `env`, or `on` for a system such as `darwin`. Without it that version is left out, with the reason, and the others go on. If a version cannot be made on a computer but lies there already, copied over from another one, it is taken as it is, and what is made from it can be made. `quick` is another way to make it with `--quick`, `onlyWhenAsked` keeps it out of a plain `make`, `env` sets variables. `{page}` is where the version `page` lies, `{stamp}` the time and commit, `{folder}` the folder of `{out}`.

**twins** are written by hand more than once. `source` is the original, each copy says which files follow it. The `proof` is a command that ends with 0 if both do the same. Without one, `agree drawing app --because "tried on a phone"` notes it on your word, with the reason.

**made** are files that a program writes and git keeps. `make` writes them again when what they come from has changed, and so does `agree` before it runs a proof. `soft: true`: old is worth a word, but `check` does not fail.

**whole** lists files that all have to belong to some twin. A new file that nobody has thought about is named until it does.

`root` is the folder the patterns start from, if the config lies further down (`'..'`). Commands always run beside the config.

## How it knows

`lockstep.lock.json` belongs into git. It holds, for every copy, git's own id of each file at the moment both agreed. So it does not matter who changed what, in which branch or on which computer: when the original is another one, the copy is behind. Lines that are only a comment and empty lines do not count. What was made on this computer stands in `<out>/made.json`, which does not belong into git.

A lock in conflict after a merge: take either side, then `status` shows what to prove again.

It cannot see whether a proof looks at the right thing. A new feature needs a new case in the proof.

    node --test test/lockstep.test.mjs   the tests
