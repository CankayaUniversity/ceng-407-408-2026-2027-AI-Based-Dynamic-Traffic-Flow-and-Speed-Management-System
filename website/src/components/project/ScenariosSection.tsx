import { plannedCategories } from '../../data/categoryData'
import { scenariosIntro } from '../../data/projectContent'
import { CategoryGrid } from '../CategoryGrid'
import { SectionHeader } from '../SectionHeader'
import { Chip, ProjectSection, SubHeading } from './ProjectSection'

export function ScenariosSection() {
  return (
    <ProjectSection id="scenarios">
      <SectionHeader {...scenariosIntro} />
      <div className="mt-10">
        <CategoryGrid />
      </div>
      <SubHeading className="mt-10">Still to be simulated</SubHeading>
      <div className="mt-3 flex flex-wrap gap-2">
        {plannedCategories.map((category) => (
          <Chip key={category.number}>
            {category.number} · {category.title}
          </Chip>
        ))}
      </div>
    </ProjectSection>
  )
}
