// The compiler parses in-memory source only. No repository config or modules are loaded.
const ts = require('../../frontend/node_modules/typescript/lib/typescript.js')
const fs = require('node:fs')

const input = JSON.parse(fs.readFileSync(0, 'utf8'))
const result = Object.create(null)

for (const [path, text] of Object.entries(input)) {
  const file = ts.createSourceFile(path, text, ts.ScriptTarget.Latest, false)
  const lineAt = (offset) => file.getLineAndCharacterOfPosition(offset).line + 1
  const references = []
  const symbols = []
  const pending = [file]
  while (pending.length) {
    const node = pending.pop()
    const start = node.getStart(file)
    const line = lineAt(start)
    let kind = null
    if (ts.isFunctionDeclaration(node) || ts.isMethodDeclaration(node)) kind = 'function'
    if (ts.isClassDeclaration(node)) kind = 'class'
    if (ts.isInterfaceDeclaration(node)) kind = 'interface'
    if (ts.isTypeAliasDeclaration(node)) kind = 'type'
    if (ts.isEnumDeclaration(node)) kind = 'enum'
    if (ts.isVariableDeclaration(node)) kind = node.initializer && (ts.isArrowFunction(node.initializer) || ts.isFunctionExpression(node.initializer)) ? 'function' : 'variable'
    if (kind && node.name && ts.isIdentifier(node.name)) symbols.push({path, name:node.name.text, kind, line, end_line:lineAt(node.end)})
    let specifier = null
    if (ts.isImportDeclaration(node) || ts.isExportDeclaration(node)) specifier = node.moduleSpecifier
    if (ts.isImportEqualsDeclaration(node) && ts.isExternalModuleReference(node.moduleReference)) specifier = node.moduleReference.expression
    if (ts.isCallExpression(node) && (node.expression.kind === ts.SyntaxKind.ImportKeyword || (ts.isIdentifier(node.expression) && node.expression.text === 'require'))) {
      specifier = node.arguments[0]
    }
    if (specifier && ts.isStringLiteral(specifier)) references.push({ names:[specifier.text], line, statement:node.getText(file).split(/\r?\n/,1)[0].slice(0,550), resolver:'frontend' })
    ts.forEachChild(node, (child) => { pending.push(child) })
  }
  result[path] = { symbols:symbols.sort((a,b) => a.line-b.line), references:references.sort((a,b) => a.line-b.line), error:file.parseDiagnostics.length > 0 }
}

process.stdout.write(JSON.stringify(result))
