import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Toolbar } from './Toolbar'

describe('Toolbar', () => {
  it('updates query and triggers actions', async () => {
    const user = userEvent.setup()
    const onQueryChange = vi.fn()
    const onReset = vi.fn()
    const onFit = vi.fn()

    render(
      <Toolbar
        query=""
        onQueryChange={onQueryChange}
        resolutions={{ project: true, stdlib: true, builtin: true, external: true }}
        onToggleResolution={() => {}}
        onReset={onReset}
        onFit={onFit}
        onLoadDocument={() => {}}
        onLoadError={() => {}}
        loadedFileName={null}
      />,
    )

    await user.type(screen.getByPlaceholderText('Search function qualname'), 'analyze')
    expect(onQueryChange).toHaveBeenCalled()

    await user.click(screen.getByRole('button', { name: 'Reset' }))
    expect(onReset).toHaveBeenCalledTimes(1)

    await user.click(screen.getByRole('button', { name: 'Fit view' }))
    expect(onFit).toHaveBeenCalledTimes(1)
  })
})
