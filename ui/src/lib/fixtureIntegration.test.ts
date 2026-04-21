import fixture from '../fixtures/repoflow-output.json'
import { parseAnalysisDocument } from './parseDocument'
import { toGraphModel } from './transform'

describe('fixture integration', () => {
  it('parses repoflow output fixture and transforms it for rendering', () => {
    const parsed = parseAnalysisDocument(fixture)
    const model = toGraphModel(parsed)
    expect(model.nodes.length).toBeGreaterThan(0)
    expect(model.edges.length).toBeGreaterThan(0)
    expect(model.nodes.some((node) => node.data.isEntry)).toBe(true)
  })
})
