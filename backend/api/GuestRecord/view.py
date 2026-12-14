# views.py
from rest_framework import viewsets, filters
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Sum, Q
from datetime import date
from .model import GuestRecord
from .serializer import GuestRecordSerializer

class GuestRecordViewSet(viewsets.ModelViewSet):
    serializer_class = GuestRecordSerializer
    permission_classes = [IsAuthenticated]

    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['guest', 'event', 'select', 'pay_later']
    search_fields = ['guest__first_name', 'guest__surname', 'event', 'select']

    def get_queryset(self):
        return GuestRecord.objects.filter(guest__user=self.request.user).order_by('date')

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)

        queryset = self.filter_queryset(
            self.get_queryset()
        ).order_by('date', 'id')

        aavel_total = queryset.filter(
            select='aavel'
        ).aggregate(
            Sum('amount')
        )['amount__sum'] or 0

        mukel_total = queryset.filter(
            select='mukel'
        ).aggregate(
            Sum('amount')
        )['amount__sum'] or 0

        difference = aavel_total - mukel_total

        totals = {
            "aavel_total": aavel_total,
            "mukel_total": mukel_total,
            "difference": difference
        }

        aavel_running = 0
        mukel_running = 0
        prev_valta_total = 0

        running_map = {}

        for record in queryset:

            if record.select == "aavel":
                aavel_running += record.amount
            else:
                mukel_running += record.amount

            current_valta_total = min(
                aavel_running,
                mukel_running
            )

            valta = current_valta_total - prev_valta_total

            current_difference = (
                aavel_running - mukel_running
            )

            if (
                prev_valta_total == 0 and
                current_valta_total == 0
            ):
                if record.select == "aavel":
                    chadhavo = float(record.amount)
                    jama = 0
                else:
                    chadhavo = 0
                    jama = float(record.amount)

            else:
                if current_difference > 0:
                    chadhavo = 0
                    jama = float(current_difference)

                elif current_difference < 0:
                  chadhavo = abs(float(current_difference))
                  jama = 0

                else:
                    chadhavo = 0
                    jama = 0

            prev_valta_total = current_valta_total

            running_map[str(record.id)] = {
                "valta": float(valta),
                "chadhavo": float(chadhavo),
                "jama": float(jama),
            }

        for item in response.data["results"]:
            calc = running_map.get(str(item["id"]), {})

            item["valta"] = calc.get("valta", 0)
            item["chadhavo"] = calc.get("chadhavo", 0)
            item["jama"] = calc.get("jama", 0)

        response.data["results"] = [
            totals
        ] + response.data["results"]

        return response

    @action(detail=False, methods=['get'])
    def today(self, request):
        today_date = date.today()
        queryset = self.get_queryset().filter(date=today_date)
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        today_date = date.today()
        queryset = self.get_queryset().filter(date__gt=today_date).order_by('date')
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
