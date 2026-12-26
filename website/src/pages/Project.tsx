import { Container } from '../components/Container'
import { DocumentTitle } from '../components/layout/DocumentTitle'
import { DataSection } from '../components/project/DataSection'
import { EvaluationSection } from '../components/project/EvaluationSection'
import { PipelineSection } from '../components/project/PipelineSection'
import { ProblemSection } from '../components/project/ProblemSection'
import { ProjectSubnav } from '../components/project/ProjectSubnav'
import { ScenariosSection } from '../components/project/ScenariosSection'
import { ResultsSection } from '../components/project/ResultsSection'
import { SafetySection } from '../components/project/SafetySection'
import { SectionHeader } from '../components/SectionHeader'
import { projectIntro } from '../data/projectContent'

export function Project() {
  return (
    <>
      <DocumentTitle title="Project" />
      <header className="bg-grid-light border-b border-line bg-white">
        <Container className="py-14 sm:py-16">
          <SectionHeader {...projectIntro} as="h1" />
        </Container>
      </header>
      <ProjectSubnav />
      <ProblemSection />
      <PipelineSection />
      <SafetySection />
      <EvaluationSection />
      <ScenariosSection />
      <ResultsSection />
      <DataSection />
    </>
  )
}
