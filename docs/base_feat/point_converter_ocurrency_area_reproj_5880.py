"""
Model exported as python.
Name : Converte pontos para área de ocorrência
Group : 
With QGIS : 34409
"""

from typing import Any, Optional

from qgis.core import QgsProcessing
from qgis.core import QgsProcessingAlgorithm
from qgis.core import QgsProcessingContext
from qgis.core import QgsProcessingFeedback, QgsProcessingMultiStepFeedback
from qgis.core import QgsProcessingParameterVectorLayer
from qgis.core import QgsProcessingParameterNumber
from qgis.core import QgsProcessingParameterFeatureSink
from qgis.core import QgsCoordinateReferenceSystem
from qgis import processing


class ConvertePontosParaReaDeOcorrncia(QgsProcessingAlgorithm):

    def initAlgorithm(self, config: Optional[dict[str, Any]] = None):
        self.addParameter(QgsProcessingParameterVectorLayer('entrada_de_vetor_com_as_ocorrncias_das_espcies', 'Entrada de vetor com as ocorrências das espécies', types=[QgsProcessing.TypeVectorPoint], defaultValue=None))
        self.addParameter(QgsProcessingParameterNumber('largura_do_buffer', 'Largura do Buffer', type=QgsProcessingParameterNumber.Double, minValue=0, maxValue=100000, defaultValue=100))
        self.addParameter(QgsProcessingParameterFeatureSink('__bufferizada', '__bufferizada', type=QgsProcessing.TypeVectorPolygon, createByDefault=True, supportsAppend=True, defaultValue=None))
        self.addParameter(QgsProcessingParameterFeatureSink('__dissolvido', '__dissolvido', type=QgsProcessing.TypeVectorAnyGeometry, createByDefault=True, defaultValue=None))
        self.addParameter(QgsProcessingParameterFeatureSink('__reprojetada', '__reprojetada', type=QgsProcessing.TypeVectorAnyGeometry, createByDefault=True, supportsAppend=True, defaultValue=None))
        self.addParameter(QgsProcessingParameterFeatureSink('__suavizado', '__suavizado', type=QgsProcessing.TypeVectorAnyGeometry, createByDefault=True, supportsAppend=True, defaultValue=None))

    def processAlgorithm(self, parameters: dict[str, Any], context: QgsProcessingContext, model_feedback: QgsProcessingFeedback) -> dict[str, Any]:
        # Use a multi-step feedback, so that individual child algorithm progress reports are adjusted for the
        # overall progress through the model
        feedback = QgsProcessingMultiStepFeedback(4, model_feedback)
        results = {}
        outputs = {}

        # Reprojetar camada
        alg_params = {
            'CONVERT_CURVED_GEOMETRIES': False,
            'INPUT': parameters['entrada_de_vetor_com_as_ocorrncias_das_espcies'],
            'OPERATION': None,
            'TARGET_CRS': QgsCoordinateReferenceSystem('EPSG:5880'),
            'OUTPUT': parameters['__reprojetada']
        }
        outputs['ReprojetarCamada'] = processing.run('native:reprojectlayer', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
        results['__reprojetada'] = outputs['ReprojetarCamada']['OUTPUT']

        feedback.setCurrentStep(1)
        if feedback.isCanceled():
            return {}

        # Buffer
        alg_params = {
            'DISSOLVE': False,
            'DISTANCE': parameters['largura_do_buffer'],
            'END_CAP_STYLE': 0,  # Arredondado
            'INPUT': outputs['ReprojetarCamada']['OUTPUT'],
            'JOIN_STYLE': 0,  # Arredondado
            'MITER_LIMIT': 2,
            'SEGMENTS': 5,
            'SEPARATE_DISJOINT': False,
            'OUTPUT': parameters['__bufferizada']
        }
        outputs['Buffer'] = processing.run('native:buffer', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
        results['__bufferizada'] = outputs['Buffer']['OUTPUT']

        feedback.setCurrentStep(2)
        if feedback.isCanceled():
            return {}

        # Dissolver
        alg_params = {
            'FIELD': ['species_database_source'],
            'INPUT': outputs['Buffer']['OUTPUT'],
            'SEPARATE_DISJOINT': False,
            'OUTPUT': parameters['__dissolvido']
        }
        outputs['Dissolver'] = processing.run('native:dissolve', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
        results['__dissolvido'] = outputs['Dissolver']['OUTPUT']

        feedback.setCurrentStep(3)
        if feedback.isCanceled():
            return {}

        # Suavização
        alg_params = {
            'INPUT': outputs['Dissolver']['OUTPUT'],
            'ITERATIONS': 5,
            'MAX_ANGLE': 180,
            'OFFSET': 0.25,
            'OUTPUT': parameters['__suavizado']
        }
        outputs['Suavizao'] = processing.run('native:smoothgeometry', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
        results['__suavizado'] = outputs['Suavizao']['OUTPUT']
        return results

    def name(self) -> str:
        return 'Converte pontos para área de ocorrência'

    def displayName(self) -> str:
        return 'Converte pontos para área de ocorrência'

    def group(self) -> str:
        return ''

    def groupId(self) -> str:
        return ''

    def createInstance(self):
        return self.__class__()
