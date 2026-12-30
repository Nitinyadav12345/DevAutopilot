from rest_framework import serializers


class ErrorDetailSerializer(serializers.Serializer):
    code = serializers.CharField()
    message = serializers.CharField()
    request_id = serializers.UUIDField()


class ErrorSerializer(serializers.Serializer):
    error = ErrorDetailSerializer()
