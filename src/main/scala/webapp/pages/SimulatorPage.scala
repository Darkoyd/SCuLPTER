package webapp.pages

import com.raquo.laminar.api.L.{*, given}

// The 3D simulator is a separate static app (simulador/). The deploy copies it into dist/simulador.
object SimulatorPage:
    def render(): Element =
        iframe(
            className := "simulator-frame",
            src := "/SCuLPTER/simulador/",
            title := "SCuLPT 3D simulator"
        )
end SimulatorPage
